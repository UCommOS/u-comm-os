"""Unit tests for ``ucomm_backlog.sync`` (spec §12.1, TestSync)."""
import json
import tempfile
import unittest
from pathlib import Path

import fakegh
import seedfactory
from ucomm_backlog import gh, model, reconcile, sync, verify


class TestSync(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)
        self.map_path = self.dir / "issue-map.json"
        self.journal_path = self.dir / "journal.jsonl"
        self.backlog = model.from_doc(seedfactory.make_seed(), sha256="ab" * 32)
        self.by_id = model.index(self.backlog)
        empty = reconcile.Snapshot(seedfactory.REPOSITORY, "2026-12-16T00:00:00Z", [], [], {})
        self.plan = reconcile.build_plan(self.backlog, empty)
        self.sha = self.plan.sha256()

    def pacer(self):
        return gh.Pacer(min_interval=0.0, sleeper=lambda seconds: None)

    def apply(self, client, **options):
        """apply() with the seed the plan was built from; issue bodies are rendered at apply time."""
        return sync.apply(
            self.plan,
            options.pop("sha", self.sha),
            self.backlog,
            client,
            pacer=self.pacer(),
            map_path=self.map_path,
            journal=sync.Journal(self.journal_path),
            **options,
        )

    def journal(self):
        return [json.loads(line) for line in self.journal_path.read_text(encoding="utf-8").splitlines()]

    def number_by_title(self, client, title):
        return next(number for number, issue in client.issues.items() if issue["title"] == title)

    # ---- ordering and resume --------------------------------------------------
    def test_order_and_resume(self):
        client = fakegh.FakeClient(fail_at=5)
        with self.assertRaises(sync.ApplyError):
            self.apply(client)
        self.assertEqual(client.writes, 5)
        self.assertEqual([call[0] for call in client.calls], ["create_milestone"] * 2 + ["create_label"] * 3)

        client.fail_at = None
        result = self.apply(client)  # the same approved plan, re-run against live state
        names = [call[0] for call in client.calls[5:]]
        self.assertEqual(names[:10], ["create_label"] * 10)
        self.assertEqual(names[10:19], ["create_issue"] * 9)
        self.assertEqual(names[19:26], ["add_sub_issue"] * 7)
        self.assertEqual(names[26:], ["add_blocked_by"] * 5)

        creates = [call[1][0] for call in client.calls if call[0] == "create_issue"]
        self.assertEqual(
            creates,
            ["[E00] Alpha", "[E01] Beta", "[F00.01] First", "[F01.01] Second", "[S00.01.01] Start",
             "[S00.01.02] Gate", "[S01.01.01] Build", "[S01.01.02] Test", "[S01.02.01] Research"],
        )
        self.assertEqual(
            result.written, {"create_label": 10, "create_issue": 9, "add_sub_issue": 7, "add_blocked_by": 5}
        )
        self.assertEqual(result.skipped, {"create_milestone": 2, "create_label": 2})
        self.assertEqual(len(client.milestones), 2)
        self.assertEqual(len(client.labels), 12)
        self.assertEqual(len(client.issues), 9)

        # Parents are resolved from the numbers GitHub returned, not from list positions.
        build = client.issues[self.number_by_title(client, "[S01.01.01] Build")]
        self.assertEqual(build["parent"], self.number_by_title(client, "[F01.01] Second"))
        feature = client.issues[self.number_by_title(client, "[F01.01] Second")]
        self.assertEqual(feature["parent"], self.number_by_title(client, "[E01] Beta"))

        # Dependencies landed on the right issues, with issue ids rather than numbers.
        test = client.issues[self.number_by_title(client, "[S01.01.02] Test")]
        self.assertEqual(sorted(test["blocked_by"]), sorted([
            self.number_by_title(client, "[S01.01.01] Build"), self.number_by_title(client, "[S00.01.01] Start")
        ]))

        # The journal records the failure and then the resumed writes.
        entries = self.journal()
        self.assertEqual(sum(1 for entry in entries if entry["status"] == "error"), 1)
        self.assertEqual(sum(1 for entry in entries if entry["status"] == "ok"), 35)
        self.assertEqual(sum(1 for entry in entries if entry["status"] == "skipped"), 4)

        # Bodies link dependencies to the real issue numbers.
        self.assertIn(build["url"], test["body"])
        self.assertEqual(test["body"].split("\n")[0], "<!-- ucomm-id: S01.01.02 -->")

    # ---- idempotency ----------------------------------------------------------
    def test_idempotent(self):
        client = fakegh.FakeClient()
        first = self.apply(client)
        second = self.apply(client)  # same plan again: nothing left to write
        self.assertEqual(sum(first.written.values()), 35)
        self.assertEqual(sum(second.written.values()), 0)
        self.assertEqual(second.skipped["create_issue"], 9)
        self.assertEqual(client.writes, 35)

        # A fresh plan built from live state is empty, and verification passes.
        id_map = sync.load_map(self.map_path)
        fresh = reconcile.build_plan(self.backlog, client.snapshot(), id_map=id_map)
        self.assertEqual(fresh.operations, [])
        report = verify.run(self.backlog, client.snapshot(), id_map=id_map)
        self.assertTrue(report["ok"], report["problems"])

    # ---- approval gate --------------------------------------------------------
    def test_plan_hash_gate(self):
        client = fakegh.FakeClient()
        for bad in (None, "", "0" * 64, "abc", "AB" * 32):
            with self.assertRaises(sync.Refused, msg=repr(bad)):
                self.apply(client, sha=bad)
        self.assertEqual(client.calls, [])
        self.assertFalse(self.map_path.exists())
        self.assertFalse(self.journal_path.exists())

    def test_plan_with_findings_is_refused(self):
        snapshot, id_map = seedfactory.populated(seedfactory.make_seed(), self.backlog)
        issues = [dict(issue) for issue in snapshot.issues]
        issues[4]["body"] = issues[4]["body"].replace("Start.", "Edited.")
        live = reconcile.Snapshot(snapshot.repository, snapshot.taken_at, issues, snapshot.labels, snapshot.milestones)
        plan = reconcile.build_plan(self.backlog, live, id_map=id_map)
        client = fakegh.FakeClient()
        with self.assertRaises(sync.Refused):
            sync.apply(plan, plan.sha256(), self.backlog, client, pacer=self.pacer())
        self.assertEqual(client.calls, [])

    def test_tampered_plan_is_refused(self):
        doc = self.plan.doc()
        doc["operations"][0]["args"]["title"] = "renamed by someone"
        tampered = reconcile.Plan.from_doc(doc)
        client = fakegh.FakeClient()
        with self.assertRaises(sync.Refused):
            sync.apply(tampered, self.sha, self.backlog, client, pacer=self.pacer())
        self.assertEqual(client.calls, [])

    def test_plan_built_from_another_seed_is_refused(self):
        seed = seedfactory.clone(seedfactory.make_seed())
        seed["stories"][0]["title"] = "Start revised"
        other = model.from_doc(seed, sha256="cd" * 32)
        client = fakegh.FakeClient()
        with self.assertRaises(sync.Refused):
            sync.apply(self.plan, self.sha, other, client, pacer=self.pacer())
        self.assertEqual(client.calls, [])

    # ---- map and journal ------------------------------------------------------
    def test_map_roundtrip(self):
        self.apply(fakegh.FakeClient())
        doc = sync.load_map(self.map_path)
        self.assertEqual(doc["schema_version"], 1)
        self.assertEqual(doc["repository"], seedfactory.REPOSITORY)
        self.assertEqual(doc["backlog_sha256"], "ab" * 32)
        self.assertEqual(len(doc["items"]), 9)
        self.assertEqual(doc["items"]["E00"]["issue_number"], 1)
        self.assertEqual(doc["items"]["E00"]["issue_id"], 1001)
        self.assertIsNone(doc["items"]["E00"]["project_item_id"])

        sync.write_map(self.dir / "again.json", doc)
        self.assertEqual(sync.load_map(self.dir / "again.json"), doc)

        self.map_path.write_text("{not json", encoding="utf-8")
        with self.assertRaises(ValueError):
            sync.load_map(self.map_path)
        doc["schema_version"] = 99
        sync.write_map(self.map_path, doc)
        with self.assertRaises(ValueError):
            sync.load_map(self.map_path)

    def test_map_is_written_after_every_issue(self):
        client = fakegh.FakeClient(fail_at=21)  # after 2 milestones + 12 labels, the seventh issue create fails
        with self.assertRaises(sync.ApplyError):
            self.apply(client)
        items = sync.load_map(self.map_path)["items"]
        self.assertEqual(sorted(items), ["E00", "E01", "F00.01", "F01.01", "S00.01.01", "S00.01.02"])

    def test_only_project_touches_no_issues(self):
        client = fakegh.FakeClient()
        result = sync.apply(self.plan, self.sha, self.backlog, client, only="project", pacer=self.pacer())
        self.assertEqual(result.written, {})
        self.assertEqual(client.writes, 0)

    def test_unknown_scope_is_refused(self):
        with self.assertRaises(ValueError):
            sync.apply(self.plan, self.sha, self.backlog, fakegh.FakeClient(), only="everything", pacer=self.pacer())


if __name__ == "__main__":
    unittest.main()
