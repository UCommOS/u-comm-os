"""Unit tests for ``ucomm_backlog.reconcile`` (spec §12.1, TestReconcile)."""
import unittest

import seedfactory
from ucomm_backlog import model, reconcile

TAKEN_AT = "2026-12-16T00:00:00Z"


def snap(issues=(), labels=(), milestones=None):
    return reconcile.Snapshot(
        repository=seedfactory.REPOSITORY,
        taken_at=TAKEN_AT,
        issues=list(issues),
        labels=list(labels),
        milestones=dict(milestones or {}),
    )


def with_issues(snapshot, issues):
    return reconcile.Snapshot(snapshot.repository, snapshot.taken_at, list(issues), snapshot.labels, snapshot.milestones)


class TestReconcile(unittest.TestCase):
    def setUp(self):
        self.seed = seedfactory.make_seed()
        self.backlog = model.from_doc(self.seed, sha256="ab" * 32)

    def ids(self, plan, op):
        return [entry["id"] for entry in plan.operations if entry["op"] == op]

    def kinds(self, plan):
        return {(entry["op"], entry["id"]) for entry in plan.operations}

    # ---- empty repository -----------------------------------------------------
    def test_empty_snapshot(self):
        plan = reconcile.build_plan(self.backlog, snap())
        counts = plan.counts
        self.assertEqual(counts["creates"], 9)
        self.assertEqual(counts["updates"], 0)
        self.assertEqual(counts["milestones"], 2)
        self.assertEqual(counts["labels"], 12)
        self.assertEqual(counts["sub_issue_links"], 7)
        self.assertEqual(counts["blocked_by_links"], 5)
        self.assertFalse(plan.has_blocking_findings)
        ops = [entry["op"] for entry in plan.operations]
        self.assertEqual(ops[:2], ["create_milestone"] * 2)
        self.assertEqual(ops[2:14], ["create_label"] * 12)
        self.assertEqual(
            self.ids(plan, "create_issue"),
            ["E00", "E01", "F00.01", "F01.01", "S00.01.01", "S00.01.02", "S01.01.01", "S01.01.02", "S01.02.01"],
        )
        self.assertEqual(self.ids(plan, "add_sub_issue"), ["F00.01", "F01.01", "S00.01.01", "S00.01.02", "S01.01.01", "S01.01.02", "S01.02.01"])
        self.assertEqual(self.ids(plan, "add_blocked_by"), ["S00.01.02", "S01.01.01", "S01.01.02", "S01.01.02", "S01.02.01"])
        self.assertEqual(len(plan.sha256()), 64)
        self.assertEqual(reconcile.Plan.from_doc(plan.doc()).sha256(), plan.sha256())
        self.assertEqual(plan.doc()["backlog_sha256"], "ab" * 32)

    def test_issue_ops_carry_labels_and_milestone(self):
        plan = reconcile.build_plan(self.backlog, snap())
        story = next(entry for entry in plan.operations if entry["op"] == "create_issue" and entry["id"] == "S00.01.02")
        self.assertEqual(story["args"]["milestone"], "M0 Foundation")
        self.assertEqual(sorted(story["args"]["labels"]), sorted(["risk:R1", "priority:P0", "area:foundation", "gate", "type:story"]))
        research = next(entry for entry in plan.operations if entry["op"] == "create_issue" and entry["id"] == "S01.02.01")
        self.assertIn("research", research["args"]["labels"])
        self.assertIsNone(story["args"]["type_name"])

    def test_native_issue_types_replace_type_labels(self):
        plan = reconcile.build_plan(self.backlog, snap(), type_mode="native")
        self.assertEqual(plan.counts["labels"], 9)
        epic = next(entry for entry in plan.operations if entry["op"] == "create_issue" and entry["id"] == "E00")
        self.assertEqual(epic["args"]["type_name"], "Epic")
        self.assertNotIn("type:epic", epic["args"]["labels"])

    def test_milestone_and_label_ops(self):
        plan = reconcile.build_plan(self.backlog, snap(labels=["risk:R2"]))
        self.assertEqual(plan.counts["labels"], 11)
        first = plan.operations[0]
        self.assertEqual(first["op"], "create_milestone")
        self.assertEqual(first["id"], "M0")
        self.assertEqual(first["args"]["title"], "M0 Foundation")
        self.assertEqual([entry["id"] for entry in plan.operations if entry["op"] == "create_milestone"], ["M0", "M1"])
        for entry in plan.operations:
            if entry["op"] == "create_label":
                self.assertRegex(entry["args"]["color"], r"^[0-9a-f]{6}$")
                self.assertLessEqual(len(entry["args"]["description"]), 100)
        area = next(entry for entry in plan.operations if entry["op"] == "create_label" and entry["id"] == "area:platform")
        self.assertEqual(area["args"]["description"], "Area: Platform")  # the seed's area name, not the slug
        self.assertEqual(reconcile.area_slug("Security/test"), "security-test")
        with self.assertRaises(ValueError):
            reconcile.label_spec("area:platform")  # area labels carry no fixed description

    # ---- existing issues ------------------------------------------------------
    def test_existing_match(self):
        snapshot, id_map = seedfactory.populated(self.seed, self.backlog)
        plan = reconcile.build_plan(self.backlog, snapshot, id_map=id_map)
        self.assertEqual(plan.operations, [])
        self.assertFalse(plan.has_blocking_findings)
        self.assertEqual(plan.counts["creates"], 0)
        self.assertEqual(plan.counts["updates"], 0)

        # Matched by title only (no marker): flagged for review, never adopted automatically.
        only_title = dict(snapshot.issues[0], body="A human wrote this.")
        plan2 = reconcile.build_plan(self.backlog, with_issues(snapshot, [only_title] + snapshot.issues[1:]), id_map=id_map)
        self.assertTrue(plan2.has_blocking_findings)
        self.assertEqual([entry["id"] for entry in plan2.review], ["E00"])
        self.assertEqual(plan2.review[0]["number"], only_title["number"])
        self.assertNotIn("E00", self.ids(plan2, "create_issue"))

    def test_ambiguous(self):
        snapshot, id_map = seedfactory.populated(self.seed, self.backlog)
        duplicate = dict(snapshot.issues[0], number=99, id=1099, url="https://github.com/example/org-repo/issues/99")
        plan = reconcile.build_plan(self.backlog, with_issues(snapshot, snapshot.issues + [duplicate]), id_map=id_map)
        self.assertEqual([entry["id"] for entry in plan.ambiguous], ["E00"])
        self.assertEqual(sorted(plan.ambiguous[0]["numbers"]), [1, 99])
        self.assertTrue(plan.has_blocking_findings)
        self.assertNotIn("E00", self.ids(plan, "create_issue"))

    def test_conflict(self):
        snapshot, id_map = seedfactory.populated(self.seed, self.backlog)
        issues = [dict(issue) for issue in snapshot.issues]
        issues[4]["body"] = issues[4]["body"].replace("No unrelated implementation.", "edited by a human")
        plan = reconcile.build_plan(self.backlog, with_issues(snapshot, issues), id_map=id_map)
        self.assertEqual([entry["id"] for entry in plan.conflicts], ["S00.01.01"])
        self.assertNotIn(("update_issue_body", "S00.01.01"), self.kinds(plan))
        self.assertTrue(plan.has_blocking_findings)

    def test_seed_change_schedules_update(self):
        snapshot, id_map = seedfactory.populated(self.seed, self.backlog)
        seed = seedfactory.clone(self.seed)
        seed["stories"][0]["title"] = "Start revised"
        revised = model.from_doc(seed, sha256="cd" * 32)
        plan = reconcile.build_plan(revised, snapshot, id_map=id_map)
        kinds = self.kinds(plan)
        self.assertIn(("update_issue_title", "S00.01.01"), kinds)
        self.assertIn(("update_issue_body", "S00.01.01"), kinds)
        self.assertIn(("update_issue_body", "F00.01"), kinds)  # the feature lists its stories
        self.assertFalse(plan.has_blocking_findings)
        self.assertEqual(plan.counts["creates"], 0)

    def test_missing_links_and_labels_are_scheduled(self):
        snapshot, id_map = seedfactory.populated(self.seed, self.backlog)
        issues = [dict(issue) for issue in snapshot.issues]
        issues[4]["labels"] = [label for label in issues[4]["labels"] if not label.startswith("risk:")]
        issues[4]["parent"] = None
        issues[5]["blocked_by"] = []
        plan = reconcile.build_plan(self.backlog, with_issues(snapshot, issues), id_map=id_map)
        kinds = self.kinds(plan)
        self.assertIn(("update_issue_labels", "S00.01.01"), kinds)
        self.assertIn(("add_sub_issue", "S00.01.01"), kinds)
        self.assertIn(("add_blocked_by", "S00.01.02"), kinds)
        self.assertFalse(plan.has_blocking_findings)

    def test_changed_risk_label_goes_to_review(self):
        snapshot, id_map = seedfactory.populated(self.seed, self.backlog)
        issues = [dict(issue) for issue in snapshot.issues]
        issues[4]["labels"] = ["risk:R1" if label == "risk:R2" else label for label in issues[4]["labels"]]
        plan = reconcile.build_plan(self.backlog, with_issues(snapshot, issues), id_map=id_map)
        self.assertEqual([entry["id"] for entry in plan.review], ["S00.01.01"])
        self.assertNotIn(("update_issue_labels", "S00.01.01"), self.kinds(plan))
        self.assertTrue(plan.has_blocking_findings)

    def test_orphans_are_reported_not_touched(self):
        snapshot, id_map = seedfactory.populated(self.seed, self.backlog)
        orphan = dict(snapshot.issues[0], number=42, id=1042, title="[S99.99.99] Unknown", body="<!-- ucomm-id: S99.99.99 -->\n")
        plan = reconcile.build_plan(self.backlog, with_issues(snapshot, snapshot.issues + [orphan]), id_map=id_map)
        self.assertEqual([entry["number"] for entry in plan.orphans], [42])
        self.assertEqual(plan.operations, [])
        self.assertFalse(plan.has_blocking_findings)

    def test_oversized_records_are_rejected_before_planning(self):
        seed = seedfactory.clone(self.seed)
        seed["stories"][0]["scope"] = "x" * 70000
        with self.assertRaises(ValueError):
            reconcile.build_plan(model.from_doc(seed, sha256="0" * 64), snap())
        [problem] = reconcile.oversized(model.from_doc(seed, sha256="0" * 64))
        self.assertTrue(problem.startswith("S00.01.01: the body has about 7"), problem)
        self.assertTrue(problem.endswith("characters, the limit is 60000"), problem)
        seed = seedfactory.clone(self.seed)
        seed["stories"][0]["title"] = "t" * 250
        with self.assertRaisesRegex(ValueError, "too long"):
            reconcile.build_plan(model.from_doc(seed, sha256="0" * 64), snap())
        self.assertEqual(reconcile.oversized(self.backlog), [])

    def test_snapshot_indexes(self):
        snapshot, _ = seedfactory.populated(self.seed, self.backlog)
        self.assertEqual(snapshot.number_by_id()["S01.01.01"], 7)
        self.assertEqual(snapshot.by_title()["[E00] Alpha"][0]["number"], 1)


if __name__ == "__main__":
    unittest.main()
