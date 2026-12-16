"""End-to-end tests of the command line with an in-memory GitHub (no network)."""
import fcntl
import io
import json
import tempfile
import unittest
from pathlib import Path

import fakegh
import seedfactory
from ucomm_backlog import cli, gh, reconcile


class TestCli(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)
        self.seed = self.dir / "backlog.json"
        self.seed.write_text(json.dumps(seedfactory.make_seed()), encoding="utf-8")
        self.plan_file = self.dir / "plan.json"
        self.report = self.dir / "report.md"
        self.verify_file = self.dir / "verify.json"
        self.map = self.dir / "issue-map.json"
        self.journal = self.dir / "journal.jsonl"
        self.client = fakegh.FakeClient()
        self.out = io.StringIO()
        self.err = io.StringIO()

    def run_cli(self, *argv):
        self.out.seek(0)
        self.out.truncate()
        self.err.seek(0)
        self.err.truncate()
        code = cli.main(
            list(argv), out=self.out, err=self.err, client=self.client,
            pacer=gh.Pacer(min_interval=0.0, sleeper=lambda seconds: None),
        )
        return code, self.out.getvalue(), self.err.getvalue()

    def plan(self):
        code, out, err = self.run_cli("plan", "--backlog", str(self.seed), "--out", str(self.plan_file), "--report", str(self.report), "--map", str(self.map))
        self.assertEqual(code, cli.EXIT_OK, err or out)
        sha = reconcile.canonical_sha256(json.loads(self.plan_file.read_text(encoding="utf-8")))
        self.assertIn(sha, out)
        self.assertIn(f"--approved-plan-sha {sha}", self.report.read_text(encoding="utf-8"))
        return sha

    def apply(self, sha, *extra):
        return self.run_cli(
            "apply", "--backlog", str(self.seed), "--plan", str(self.plan_file), "--approved-plan-sha", sha,
            "--map", str(self.map), "--journal", str(self.journal), *extra,
        )

    # ---- validate -------------------------------------------------------------
    def test_validate(self):
        code, out, err = self.run_cli("validate", "--backlog", str(self.seed))
        self.assertEqual(code, cli.EXIT_OK, err)
        self.assertIn("epics=2 features=2 stories=5 waves=4", out)
        self.assertIn("parent_links=7 dependency_edges=5", out)
        self.assertIn("ERRORS: none", out)
        self.assertEqual(self.client.calls, [])

        broken = json.loads(self.seed.read_text(encoding="utf-8"))
        broken["stories"][0]["dependencies"] = ["S09.09.99"]
        self.seed.write_text(json.dumps(broken), encoding="utf-8")
        code, out, err = self.run_cli("validate", "--backlog", str(self.seed))
        self.assertEqual(code, cli.EXIT_INVALID)
        self.assertIn("unknown dependency", err)

        code, out, err = self.run_cli("validate", "--backlog", str(self.dir / "missing.json"))
        self.assertEqual(code, cli.EXIT_INVALID)

    # ---- plan · apply · verify ------------------------------------------------
    def test_plan_apply_verify(self):
        sha = self.plan()
        report = self.report.read_text(encoding="utf-8")
        self.assertIn("| issues created | 9 |", report)
        self.assertIn("| blocked-by links | 5 |", report)
        self.assertIn("Sample body: S00.01.01", report)
        self.assertEqual(self.client.writes, 0)  # a plan writes nothing

        code, out, err = self.apply("0" * 64)  # wrong approval
        self.assertEqual(code, cli.EXIT_REFUSED)
        self.assertIn("REFUSED", err)
        self.assertEqual(self.client.calls, [])

        code, out, err = self.apply(sha)
        self.assertEqual(code, cli.EXIT_OK, err)
        self.assertEqual(self.client.writes, 35)
        self.assertIn('"create_issue": 9', out)
        self.assertEqual(len(self.client.issues), 9)

        code, out, err = self.apply(sha)  # the same approved plan again
        self.assertEqual(code, cli.EXIT_OK, err)
        self.assertEqual(self.client.writes, 35)
        skipped = next(line for line in out.splitlines() if line.startswith("skipped (already present)"))
        self.assertIn('"create_issue": 9', skipped)

        code, out, err = self.run_cli("verify", "--backlog", str(self.seed), "--map", str(self.map), "--out", str(self.verify_file))
        self.assertEqual(code, cli.EXIT_OK, err)
        report = json.loads(self.verify_file.read_text(encoding="utf-8"))
        self.assertTrue(report["ok"])
        self.assertEqual(report["project"]["status"], "not-applicable")

        self.client.issues[7]["parent"] = None  # a sub-issue link vanished
        code, out, err = self.run_cli("verify", "--backlog", str(self.seed), "--map", str(self.map), "--out", str(self.verify_file))
        self.assertEqual(code, cli.EXIT_MISMATCH)
        self.assertIn("wrong-parent S01.01.01", out)

        # A new plan from live state repairs only what is missing.
        code, out, err = self.run_cli("plan", "--backlog", str(self.seed), "--out", str(self.plan_file), "--report", str(self.report), "--map", str(self.map))
        self.assertEqual(code, cli.EXIT_OK, err)
        sha2 = reconcile.canonical_sha256(json.loads(self.plan_file.read_text(encoding="utf-8")))
        code, out, err = self.apply(sha2)
        self.assertEqual(code, cli.EXIT_OK, err)
        self.assertEqual(self.client.writes, 36)

    def test_apply_api_failure_is_resumable(self):
        sha = self.plan()
        self.client.fail_at = 6
        code, out, err = self.apply(sha)
        self.assertEqual(code, cli.EXIT_API_FAILURE)
        self.assertIn("safe to re-run", err)
        entries = [json.loads(line) for line in self.journal.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(entries[-1]["status"], "error")
        self.assertFalse(self.map.exists())  # the map is written after each issue; none was created

        self.client.fail_at = None
        code, out, err = self.apply(sha)
        self.assertEqual(code, cli.EXIT_OK, err)
        self.assertEqual(len(self.client.issues), 9)

    def test_plan_with_findings_refuses_apply(self):
        sha = self.plan()
        self.apply(sha)
        number = next(n for n, issue in self.client.issues.items() if issue["title"] == "[S00.01.01] Start")
        self.client.issues[number]["body"] = self.client.issues[number]["body"].replace("Start.", "Edited by hand.")
        code, out, err = self.run_cli("plan", "--backlog", str(self.seed), "--out", str(self.plan_file), "--report", str(self.report), "--map", str(self.map))
        self.assertEqual(code, cli.EXIT_REFUSED)
        self.assertIn("conflicts=1", out)
        conflicts = self.report.read_text(encoding="utf-8").split("## Conflicts: 1")[1].split("\n## ")[0]
        self.assertIn("| S00.01.01 | #5 |", conflicts)
        sha2 = reconcile.canonical_sha256(json.loads(self.plan_file.read_text(encoding="utf-8")))
        code, out, err = self.apply(sha2)
        self.assertEqual(code, cli.EXIT_REFUSED)
        self.assertIn("conflicts or items for review", err)
        self.assertEqual(sum(1 for call in self.client.calls if call[0].startswith("update")), 0)

    def test_apply_with_tampered_plan(self):
        sha = self.plan()
        doc = json.loads(self.plan_file.read_text(encoding="utf-8"))
        doc["operations"][2]["args"]["name"] = "risk:R0"
        self.plan_file.write_text(json.dumps(doc), encoding="utf-8")
        code, out, err = self.apply(sha)
        self.assertEqual(code, cli.EXIT_REFUSED)
        self.assertEqual(sum(1 for call in self.client.calls if call[0] == "create_label"), 0)

    def test_verify_project_states(self):
        self.plan()
        self.apply(self.plan())
        command = ("verify", "--backlog", str(self.seed), "--map", str(self.map), "--out", str(self.verify_file), "--project")
        code, out, err = self.run_cli(*command)  # no project scope: reported, not fatal
        self.assertEqual(code, cli.EXIT_OK, err)
        self.assertIn("not-applicable", out)

        def broken(number):
            raise gh.GhError("HTTP 500: Server Error", status=500)

        self.client.project_item_numbers = broken  # a transient failure never passes as "not applicable"
        code, out, err = self.run_cli(*command)
        self.assertEqual(code, cli.EXIT_API_FAILURE)

        self.client.project_item_numbers = lambda number: {issue["number"] for issue in self.client.issues.values()}
        code, out, err = self.run_cli(*command)
        self.assertEqual(code, cli.EXIT_OK, err)
        self.assertEqual(json.loads(self.verify_file.read_text(encoding="utf-8"))["project"]["items"], 9)

    def test_concurrent_apply_is_refused(self):
        sha = self.plan()
        with open(self.dir / "apply.lock", "w") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            code, out, err = self.apply(sha)
        self.assertEqual(code, cli.EXIT_REFUSED)
        self.assertIn("already running", err)
        self.assertEqual(self.client.writes, 0)

    def test_apply_with_unknown_scope(self):
        self.plan()
        with self.assertRaises(SystemExit):  # argparse rejects the choice before anything runs
            self.apply("0" * 64, "--only", "everything")
        self.assertEqual(self.client.calls, [])


if __name__ == "__main__":
    unittest.main()
