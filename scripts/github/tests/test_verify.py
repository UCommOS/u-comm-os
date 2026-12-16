"""Unit tests for ``ucomm_backlog.verify`` (spec §12.1, TestVerify)."""
import copy
import unittest

import seedfactory
from ucomm_backlog import model, reconcile, render, verify


class TestVerify(unittest.TestCase):
    def setUp(self):
        self.seed = seedfactory.make_seed()
        self.backlog = model.from_doc(self.seed, sha256="ab" * 32)
        self.snapshot, self.id_map = seedfactory.populated(self.seed, self.backlog)

    def with_issues(self, issues):
        return reconcile.Snapshot(self.snapshot.repository, self.snapshot.taken_at, issues, self.snapshot.labels, self.snapshot.milestones)

    def changed(self, backlog_id, **changes):
        issues = [dict(issue, **changes) if self.marker(issue) == backlog_id else dict(issue) for issue in self.snapshot.issues]
        return self.with_issues(issues)

    def number(self, backlog_id):
        return next(issue["number"] for issue in self.snapshot.issues if self.marker(issue) == backlog_id)

    def marker(self, issue):
        return render.marker_id(issue["body"])

    def codes(self, report, backlog_id=None):
        return sorted(p["code"] for p in report["problems"] if backlog_id is None or p["id"] == backlog_id)

    def test_clean_state_passes(self):
        report = verify.run(self.backlog, self.snapshot, id_map=self.id_map)
        self.assertTrue(report["ok"], report["problems"])
        self.assertEqual(report["problems"], [])
        self.assertEqual(report["summary"]["issues_with_marker"], 9)
        self.assertEqual(report["summary"]["parent_links_ok"], 7)
        self.assertEqual(report["summary"]["dependencies_ok"], 5)
        self.assertEqual(report["project"]["status"], "not-applicable")

    def test_missing_issue(self):
        issues = [issue for issue in self.snapshot.issues if self.marker(issue) != "S00.01.01"]
        report = verify.run(self.backlog, self.with_issues(issues), id_map=self.id_map)
        self.assertFalse(report["ok"])
        self.assertIn("missing-issue", self.codes(report, "S00.01.01"))
        self.assertIn("count-mismatch", self.codes(report))

    def test_wrong_parent(self):
        report = verify.run(self.backlog, self.changed("S01.01.01", parent=self.number("F00.01")), id_map=self.id_map)
        self.assertFalse(report["ok"])
        self.assertEqual(self.codes(report, "S01.01.01"), ["wrong-parent"])

    def test_missing_dependency(self):
        start = self.number("S00.01.01")
        blocked = [n for n in self.snapshot.issues[self.number("S01.01.02") - 1]["blocked_by"] if n != start]
        report = verify.run(self.backlog, self.changed("S01.01.02", blocked_by=blocked), id_map=self.id_map)
        self.assertFalse(report["ok"])
        self.assertEqual(self.codes(report, "S01.01.02"), ["missing-dependency"])

    def test_unexpected_dependency(self):
        report = verify.run(
            self.backlog,
            self.changed("S00.01.01", blocked_by=[self.number("S01.01.01")]),
            id_map=self.id_map,
        )
        self.assertFalse(report["ok"])
        self.assertEqual(self.codes(report, "S00.01.01"), ["unexpected-dependency"])

    def test_attribute_drift(self):
        drifted = self.changed("S00.01.01", title="[S00.01.01] Renamed", labels=[], milestone=None)
        report = verify.run(self.backlog, drifted, id_map=self.id_map)
        self.assertEqual(self.codes(report, "S00.01.01"), ["label-missing", "milestone-mismatch", "title-mismatch"])

    def test_duplicate_marker(self):
        duplicate = dict(self.snapshot.issues[0], number=77, id=1077)
        report = verify.run(self.backlog, self.with_issues(self.snapshot.issues + [duplicate]), id_map=self.id_map)
        self.assertFalse(report["ok"])
        self.assertEqual(self.codes(report, "E00"), ["duplicate-marker"])

    def test_map_mismatch(self):
        id_map = copy.deepcopy(self.id_map)
        id_map["items"]["S00.01.01"]["issue_number"] += 100
        report = verify.run(self.backlog, self.snapshot, id_map=id_map)
        self.assertFalse(report["ok"])
        self.assertEqual(self.codes(report, "S00.01.01"), ["map-mismatch"])

    def test_project_states(self):
        disabled = verify.run(self.backlog, self.snapshot, project={"status": "disabled", "reason": "token lacks the project scope"})
        self.assertEqual(disabled["project"]["status"], "not-applicable")
        self.assertIn("scope", disabled["project"]["reason"])
        self.assertTrue(disabled["ok"])

        failing = verify.run(self.backlog, self.snapshot, project={"status": "checked", "items": 8, "expected": 9})
        self.assertFalse(failing["ok"])
        self.assertEqual(self.codes(failing), ["project-item-missing"])

    def test_empty_repository_reports_everything_missing(self):
        empty = reconcile.Snapshot(self.snapshot.repository, self.snapshot.taken_at, [], [], {})
        report = verify.run(self.backlog, empty)
        self.assertFalse(report["ok"])
        self.assertEqual(self.codes(report, "E00"), ["missing-issue"])
        self.assertEqual(self.codes(report).count("missing-issue"), 9)
        self.assertIn("count-mismatch", self.codes(report))


if __name__ == "__main__":
    unittest.main()
