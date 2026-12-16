"""Unit tests for ``ucomm_backlog.gh`` and its pacer (spec §12.1, TestGh, TestPacer)."""
import json
import os
import re
import sys
import tempfile
import time
import unittest
from pathlib import Path

import fakegh
from ucomm_backlog import gh

FAKE_GH = str(Path(fakegh.__file__).resolve())
API_PREFIX = ["api", "--include"]


class TestGh(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)
        self.log = self.dir / "calls.jsonl"
        self.counter = self.dir / "counter"
        self.sleeps = []
        self.addCleanup(lambda: (Path.cwd() / "pwned.txt").unlink(missing_ok=True))

    def runner(self, **extra_env):
        options = {"max_attempts": extra_env.pop("max_attempts", 5), "timeout": extra_env.pop("timeout", 0.5)}
        env = {"FAKE_GH_LOG": str(self.log), "FAKE_GH_COUNTER": str(self.counter)}
        env.update({key: str(value) for key, value in extra_env.items()})
        return gh.GhRunner(prefix=[sys.executable, FAKE_GH], sleeper=self.sleeps.append, env=env, **options)

    def calls(self):
        if not self.log.exists():
            return []
        return [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()]

    def restart(self):
        self.log.unlink(missing_ok=True)
        self.counter.unlink(missing_ok=True)
        self.sleeps.clear()

    # ---- argument handling ----------------------------------------------------
    def test_argument_array(self):
        runner = self.runner()
        payload = '{"title": "a; echo pwned > pwned.txt", "labels": ["x y"]}'
        response = runner.run(["--method", "POST", "repos/example/org-repo/issues", "--input", "-"], input_text=payload)
        self.assertEqual(response.status, 201)
        self.assertEqual(response.data["echo"]["title"], "a; echo pwned > pwned.txt")
        calls = self.calls()
        self.assertEqual(len(calls), 1)
        self.assertEqual(
            calls[0]["argv"], API_PREFIX + ["--method", "POST", "--input", "-", "repos/example/org-repo/issues"]
        )
        self.assertEqual(calls[0]["stdin"], payload)  # passed verbatim, never through a shell
        self.assertFalse((Path.cwd() / "pwned.txt").exists())

    def test_inputs_are_validated_before_use(self):
        runner = self.runner()
        bad_calls = [
            ["repos/example/org repo/issues"],
            ["repos/example/org-repo/issues\n--flag"],
            ["repos/example/org-repo/issues;ls"],
            ["repos/example/org-repo/issues", "--input", "/etc/passwd"],
            ["--output", "/tmp/x", "repos/example/org-repo/issues"],
            ["repos/../../etc"],
            ["--method", "RM", "repos/example/org-repo"],
            ["--method", "POST"],
        ]
        for bad in bad_calls:
            with self.assertRaises(ValueError, msg=repr(bad)):
                runner.run(bad)
        self.assertEqual(self.calls(), [])  # nothing was invoked

        with self.assertRaises(ValueError):
            gh.validate_repo("example/org-repo;rm -rf")
        with self.assertRaises(ValueError):
            gh.validate_repo("example")
        self.assertEqual(gh.validate_repo("example/org-repo"), "example/org-repo")
        with self.assertRaises(ValueError):
            gh.validate_sha256("abc")
        with self.assertRaises(ValueError):
            gh.validate_sha256("zz" * 32)
        self.assertEqual(gh.validate_sha256("AB" * 32), "ab" * 32)
        self.assertEqual(gh.issue_endpoint("example/org-repo", 12, "sub_issues"), "repos/example/org-repo/issues/12/sub_issues")
        for number in (0, -1, True, "12", 1.5):
            with self.assertRaises(ValueError):
                gh.issue_endpoint("example/org-repo", number)

    # ---- timeouts and retries -------------------------------------------------
    def test_timeout_is_bounded(self):
        runner = self.runner(FAKE_GH_MODE="timeout", FAKE_GH_SLEEP="5", max_attempts=2)
        started = time.monotonic()
        with self.assertRaises(gh.GhRetryExhausted):
            runner.run(["repos/example/org-repo"])
        self.assertLess(time.monotonic() - started, 3.0)
        self.assertEqual(len(self.calls()), 2)
        self.assertEqual(self.sleeps, [60.0])

    def test_retry_after_is_honoured(self):
        self.restart()
        runner = self.runner(FAKE_GH_MODE="rate_limit_once", FAKE_GH_RETRY_AFTER="120", max_attempts=3)
        response = runner.run(["repos/example/org-repo"])
        self.assertEqual(response.status, 200)
        self.assertEqual(len(self.calls()), 2)
        self.assertEqual(self.sleeps, [120.0])

        self.restart()
        runner = self.runner(FAKE_GH_MODE="rate_limit_once", FAKE_GH_RETRY_AFTER="5000", max_attempts=3)
        runner.run(["repos/example/org-repo"])
        self.assertEqual(self.sleeps, [900.0])  # capped at 15 minutes

    def test_persistent_errors_exhaust_attempts(self):
        runner = self.runner(FAKE_GH_MODE="fail500", max_attempts=3)
        with self.assertRaises(gh.GhRetryExhausted) as context:
            runner.run(["repos/example/org-repo"])
        self.assertEqual(context.exception.status, 500)
        self.assertEqual(len(self.calls()), 3)
        self.assertEqual(self.sleeps, [60.0, 120.0])

    def test_client_errors_are_not_retried(self):
        runner = self.runner(FAKE_GH_MODE="not_found", max_attempts=3)
        with self.assertRaises(gh.GhError) as context:
            runner.run(["repos/example/org-repo/issues/999999"])
        self.assertEqual(context.exception.status, 404)
        self.assertEqual(len(self.calls()), 1)
        self.assertEqual(self.sleeps, [])

    def test_network_errors_are_retried(self):
        runner = self.runner(FAKE_GH_MODE="network_once", max_attempts=3)
        response = runner.run(["repos/example/org-repo"])
        self.assertEqual(response.status, 200)
        self.assertEqual(len(self.calls()), 2)
        self.assertEqual(self.sleeps, [60.0])

    # ---- pagination -----------------------------------------------------------
    def test_pagination(self):
        runner = self.runner(FAKE_GH_MODE="pages", FAKE_GH_TOTAL="250")
        items = runner.paginate("repos/example/org-repo/labels", per_page=100)
        self.assertEqual([item["n"] for item in items], list(range(250)))
        pages = [re.search(r"[?&]page=(\d+)", call["argv"][-1]).group(1) for call in self.calls()]
        self.assertEqual(pages, ["1", "2", "3"])

        self.restart()
        runner = self.runner(FAKE_GH_MODE="pages", FAKE_GH_TOTAL="250")
        with self.assertRaises(gh.GhError):
            runner.paginate("repos/example/org-repo/labels", per_page=100, max_pages=2)
        self.assertEqual(len(self.calls()), 2)

    def test_graphql_snapshot_pages(self):
        client = gh.GhClient(
            self.runner(FAKE_GH_MODE="pages", FAKE_GH_TOTAL="0", FAKE_GH_PAGE_SIZE="4", FAKE_GH_GQL_TOTAL="9"),
            "example/org-repo",
        )
        snapshot = client.snapshot()
        self.assertEqual([issue["number"] for issue in snapshot.issues], list(range(1, 10)))
        self.assertEqual(snapshot.repository, "example/org-repo")
        cursors = [json.loads(call["stdin"])["variables"]["endCursor"] for call in self.calls() if call["argv"][-1] == "graphql"]
        self.assertEqual(cursors, [None, "4", "8"])
        query = json.loads(next(call for call in self.calls() if call["argv"][-1] == "graphql")["stdin"])["query"]
        for field in ("parent {", "blockedBy(", "labels(", "milestone {", "pageInfo {"):
            self.assertIn(field, query)

    # ---- client writes --------------------------------------------------------
    def test_client_writes(self):
        client = gh.GhClient(self.runner(), "example/org-repo")
        client.milestones = {"M0 Foundation": 3}
        client.create_milestone("M0 Foundation", "Gate: S00.02.04")
        client.create_label("risk:R2", "d93f0b", "Risk tier R2")
        client.create_issue("[E00] Alpha", "body", ["type:epic"], milestone_title="M0 Foundation", type_name="Epic")
        client.create_issue("[E01] Beta", "body", ["type:epic"])
        client.add_sub_issue(1, 2001)
        client.add_blocked_by(7, 2005)
        client.update_issue(9, title="[S01.02.01] New")
        sent = [(call["argv"], json.loads(call["stdin"])) for call in self.calls()]
        self.assertEqual(
            sent,
            [
                (API_PREFIX + ["--method", "POST", "--input", "-", "repos/example/org-repo/milestones"],
                 {"title": "M0 Foundation", "state": "open", "description": "Gate: S00.02.04"}),
                (API_PREFIX + ["--method", "POST", "--input", "-", "repos/example/org-repo/labels"],
                 {"name": "risk:R2", "color": "d93f0b", "description": "Risk tier R2"}),
                (API_PREFIX + ["--method", "POST", "--input", "-", "repos/example/org-repo/issues"],
                 {"title": "[E00] Alpha", "body": "body", "labels": ["type:epic"], "milestone": 1, "type": "Epic"}),
                (API_PREFIX + ["--method", "POST", "--input", "-", "repos/example/org-repo/issues"],
                 {"title": "[E01] Beta", "body": "body", "labels": ["type:epic"]}),
                (API_PREFIX + ["--method", "POST", "--input", "-", "repos/example/org-repo/issues/1/sub_issues"],
                 {"sub_issue_id": 2001}),
                (API_PREFIX + ["--method", "POST", "--input", "-", "repos/example/org-repo/issues/7/dependencies/blocked_by"],
                 {"issue_id": 2005}),
                (API_PREFIX + ["--method", "PATCH", "--input", "-", "repos/example/org-repo/issues/9"],
                 {"title": "[S01.02.01] New"}),
            ],
        )

    def test_client_refuses_unknown_milestone(self):
        client = gh.GhClient(self.runner(FAKE_GH_MODE="pages", FAKE_GH_TOTAL="0"), "example/org-repo")
        with self.assertRaises(gh.GhError):
            client.create_issue("[E00] Alpha", "body", [], milestone_title="M9 Nowhere")


    # ---- creates are never retried blindly (review finding B1) ------------------
    def test_creates_are_not_retried(self):
        runner = self.runner(FAKE_GH_MODE="timeout", FAKE_GH_SLEEP="5", max_attempts=5)
        with self.assertRaises(gh.GhError) as context:
            runner.run(["--method", "POST", "--input", "-", "repos/example/org-repo/issues"], input_text="{}", idempotent=False)
        self.assertTrue(context.exception.outcome_unknown)
        self.assertEqual(len(self.calls()), 1)
        self.assertEqual(self.sleeps, [])

    def test_reads_are_still_retried(self):
        self.runner(FAKE_GH_MODE="network_once", max_attempts=3).run(["repos/example/org-repo"])
        self.assertEqual(len(self.calls()), 2)

    def test_outcome_is_known_for_definite_answers(self):
        create = ["--method", "POST", "--input", "-", "repos/example/org-repo/issues"]
        with self.assertRaises(gh.GhError) as context:
            self.runner(FAKE_GH_MODE="fail500", max_attempts=5).run(create, input_text="{}", idempotent=False)
        self.assertTrue(context.exception.outcome_unknown)  # a server error says nothing about the write
        self.assertEqual(len(self.calls()), 1)
        self.restart()
        with self.assertRaises(gh.GhError) as context:
            self.runner(FAKE_GH_MODE="not_found").run(create, input_text="{}", idempotent=False)
        self.assertFalse(context.exception.outcome_unknown)
        self.restart()
        with self.assertRaises(gh.GhError) as context:
            self.runner(FAKE_GH_MODE="rate_limit_once", max_attempts=1).run(create, input_text="{}", idempotent=False)
        self.assertFalse(context.exception.outcome_unknown)  # refused before it was processed

    def test_reset_header_is_honoured(self):
        reset = int(time.time()) + 300
        self.runner(FAKE_GH_MODE="rate_limit_once", FAKE_GH_RETRY_AFTER="", FAKE_GH_RESET=str(reset), max_attempts=2).run(["repos/example/org-repo"])
        self.assertEqual(len(self.sleeps), 1)
        self.assertTrue(290 <= self.sleeps[0] <= 300, self.sleeps)

    def test_primary_limit_headroom(self):
        reset = int(time.time()) + 120
        self.runner(FAKE_GH_REMAINING="3", FAKE_GH_RESET=str(reset)).run(["repos/example/org-repo"])
        self.assertEqual(len(self.sleeps), 1)
        self.assertTrue(110 <= self.sleeps[0] <= 120, self.sleeps)

    def test_org_issue_types(self):
        runner = self.runner(FAKE_GH_BODY='[{"name": "Feature", "is_enabled": true}, {"name": "Old", "is_enabled": false}]')
        self.assertEqual(gh.GhClient(runner, "example/org-repo").org_issue_types(), ["Feature"])
        self.assertEqual(gh.GhClient(self.runner(FAKE_GH_MODE="not_found"), "example/org-repo").org_issue_types(), [])
        with self.assertRaises(gh.GhError):  # a server error is not mistaken for "no issue types"
            gh.GhClient(self.runner(FAKE_GH_MODE="fail500", max_attempts=1), "example/org-repo").org_issue_types()

    def test_snapshot_guards(self):
        truncated = gh.GhClient(self.runner(FAKE_GH_MODE="pages", FAKE_GH_TOTAL="0", FAKE_GH_GQL_TOTAL="2", FAKE_GH_TRUNCATE="1"), "example/org-repo")
        with self.assertRaisesRegex(gh.GhError, "truncated"):
            truncated.snapshot()
        self.restart()
        milestones = '[{"title": "M0", "number": 1}, {"title": "M0", "number": 2}]'
        duplicated = gh.GhClient(self.runner(FAKE_GH_MODE="pages", FAKE_GH_TOTAL="0", FAKE_GH_MILESTONES=milestones), "example/org-repo")
        with self.assertRaisesRegex(gh.GhError, "duplicate milestone"):
            duplicated.snapshot()


class TestPacer(unittest.TestCase):
    def make(self, **options):
        clock = {"now": 0.0}
        sleeps = []

        def sleep(seconds):
            sleeps.append(seconds)
            clock["now"] += seconds

        pacer = gh.Pacer(clock=lambda: clock["now"], sleeper=sleep, **options)
        return pacer, sleeps, clock

    def test_budget(self):
        pacer, sleeps, clock = self.make(budget=3, window=100.0, min_interval=0.0)
        for _ in range(3):
            self.assertEqual(pacer.wait(), 0.0)
        self.assertEqual(sleeps, [])
        # The window is full: the next write waits until the oldest stamp leaves it.
        self.assertEqual(pacer.wait(), 100.0)
        self.assertEqual(sleeps, [100.0])
        self.assertEqual(clock["now"], 100.0)

    def test_budget_is_a_sliding_window(self):
        pacer, sleeps, clock = self.make(budget=2, window=60.0, min_interval=0.0)
        pacer.wait()
        clock["now"] = 50.0
        pacer.wait()  # two stamps at t=0 and t=50
        self.assertEqual(sleeps, [])
        clock["now"] = 61.0  # the first stamp has left the window
        self.assertEqual(pacer.wait(), 0.0)

    def test_min_interval(self):
        pacer, sleeps, _ = self.make(budget=450, window=3600.0, min_interval=8.0)
        pacer.wait()
        pacer.wait()
        self.assertEqual(sleeps, [8.0])

    def test_defaults_match_the_budget_in_the_spec(self):
        pacer = gh.Pacer()
        self.assertEqual((pacer.budget, pacer.window, pacer.min_interval), (450, 3600.0, 8.0))


if __name__ == "__main__":
    unittest.main()
