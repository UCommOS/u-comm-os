#!/usr/bin/env python3
"""A stand-in for the ``gh`` executable, plus an in-memory GitHub, for the unit tests.

``main`` behaves like ``gh api --include`` without any network access. The mode is
chosen with the environment variable ``FAKE_GH_MODE``; every invocation is appended
as one JSON line (``{"argv": [...], "stdin": ...}``) to the file named by
``FAKE_GH_LOG``. ``FakeClient`` offers the write methods of
``ucomm_backlog.gh.GhClient`` against in-memory state.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time

RATE_HEADERS = {
    "X-Ratelimit-Limit": "5000",
    "X-Ratelimit-Remaining": "4990",
    "X-Ratelimit-Reset": "1797386573",
    "X-Ratelimit-Resource": "core",
    "Content-Type": "application/json; charset=utf-8",
}


def _respond(status, reason, headers, body):
    out = "".join(f"{key}: {value}\r\n" for key, value in headers.items())
    sys.stdout.write(f"HTTP/2.0 {status} {reason}\r\n{out}\r\n{body}")
    sys.stdout.flush()


def _counter(path):
    value = 0
    if os.path.exists(path):
        value = int(open(path, encoding="utf-8").read() or 0)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(str(value + 1))
    return value


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    stdin = None
    if "--input" in argv and argv.index("--input") + 1 < len(argv) and argv[argv.index("--input") + 1] == "-":
        stdin = sys.stdin.read()
    log_path = os.environ.get("FAKE_GH_LOG")
    if log_path:
        with open(log_path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"argv": argv, "stdin": stdin}) + "\n")

    mode = os.environ.get("FAKE_GH_MODE", "ok")
    method = argv[argv.index("--method") + 1] if "--method" in argv else "GET"
    endpoint = next((a for a in argv if a == "graphql" or a.startswith(("repos/", "orgs/"))), "")
    counter_path = os.environ.get("FAKE_GH_COUNTER")
    seen = _counter(counter_path) if counter_path else 0

    if mode == "timeout":
        time.sleep(float(os.environ.get("FAKE_GH_SLEEP", "3")))
    if mode == "network_once" and seen == 0:
        sys.stderr.write("gh: error: dial tcp: TLS handshake timeout\n")
        return 1
    if mode == "not_found":
        _respond(404, "Not Found", RATE_HEADERS, '{"message":"Not Found"}')
        sys.stderr.write("gh: Not Found (HTTP 404)\n")
        return 1
    if mode == "fail500":
        _respond(500, "Internal Server Error", RATE_HEADERS, '{"message":"Server Error"}')
        sys.stderr.write("gh: Server Error (HTTP 500)\n")
        return 1
    if mode == "rate_limit_once" and seen == 0:
        retry_after = os.environ.get("FAKE_GH_RETRY_AFTER", "120")
        headers = dict(RATE_HEADERS, **{"Retry-After": retry_after, "X-Ratelimit-Remaining": "0"})
        _respond(403, "Forbidden", headers, '{"message":"You have exceeded a secondary rate limit."}')
        sys.stderr.write("gh: You have exceeded a secondary rate limit. (HTTP 403)\n")
        return 1

    if endpoint == "graphql":
        return _graphql(stdin)
    if mode == "pages":
        return _pages(endpoint)
    if method == "GET":
        _respond(200, "OK", RATE_HEADERS, os.environ.get("FAKE_GH_BODY", "{}"))
    else:
        payload = json.loads(stdin) if stdin else {}
        created = {"echo": payload, "number": 1, "id": 500001, "name": payload.get("name"),
                   "html_url": "https://github.com/example/org-repo/issues/1"}
        _respond(201, "Created", RATE_HEADERS, json.dumps(created))
    return 0


def _pages(endpoint):
    match = re.search(r"[?&]page=(\d+)", endpoint)
    per_page = re.search(r"[?&]per_page=(\d+)", endpoint)
    page = int(match.group(1)) if match else 1
    size = int(per_page.group(1)) if per_page else 30
    total = int(os.environ.get("FAKE_GH_TOTAL", "250"))
    start = (page - 1) * size
    items = [{"n": n} for n in range(start, min(start + size, total))]
    headers = dict(RATE_HEADERS)
    if start + size < total:
        base = endpoint.split("?")[0]
        headers["Link"] = f'<https://api.github.com/{base}?per_page={size}&page={page + 1}>; rel="next"'
    _respond(200, "OK", headers, json.dumps(items))
    return 0


def _graphql(stdin):
    request = json.loads(stdin) if stdin else {}
    variables = request.get("variables") or {}
    size = int(os.environ.get("FAKE_GH_PAGE_SIZE", "100"))
    total = int(os.environ.get("FAKE_GH_GQL_TOTAL", "0"))
    after = int(variables["endCursor"]) if variables.get("endCursor") else 0
    end = min(after + size, total)
    nodes = [
        {
            "number": n,
            "databaseId": 1000 + n,
            "title": f"issue {n}",
            "body": "",
            "url": f"https://github.com/example/org-repo/issues/{n}",
            "state": "OPEN",
            "labels": {"totalCount": 0, "nodes": []},
            "milestone": None,
            "parent": None,
            "blockedBy": {"totalCount": 0, "nodes": []},
        }
        for n in range(after + 1, end + 1)
    ]
    body = {
        "data": {
            "repository": {
                "hasIssuesEnabled": True,
                "issues": {
                    "totalCount": total,
                    "nodes": nodes,
                    "pageInfo": {"hasNextPage": end < total, "endCursor": str(end)},
                },
            }
        }
    }
    _respond(200, "OK", RATE_HEADERS, json.dumps(body))
    return 0


class FakeClient:
    """In-memory GitHub with the write surface of ``ucomm_backlog.gh.GhClient``."""

    def __init__(self, repository="example/org-repo", *, fail_at=None):
        from ucomm_backlog import reconcile

        self._snapshot_type = reconcile.Snapshot
        self.repository = repository
        self.milestones = {}
        self.labels = set()
        self.issues = {}
        self.next_number = 1
        self.calls = []
        self.fail_at = fail_at
        self.writes = 0

    def snapshot(self, max_pages=50):
        issues = []
        for number in sorted(self.issues):
            issue = dict(self.issues[number])
            issues.append(issue)
        return self._snapshot_type(
            repository=self.repository,
            taken_at="2026-12-16T00:00:00Z",
            issues=issues,
            labels=sorted(self.labels),
            milestones={title: m["number"] for title, m in self.milestones.items()},
        )

    def _write(self, name, *args, **kwargs):
        self.calls.append((name, args, kwargs))
        self.writes += 1
        if self.fail_at == self.writes:
            raise RuntimeError("simulated API failure")

    def create_milestone(self, title, description):
        self._write("create_milestone", title, description)
        number = len(self.milestones) + 1
        self.milestones[title] = {"number": number, "id": 500 + number, "title": title, "description": description}
        return {"number": number, "id": 500 + number}

    def create_label(self, name, color, description):
        self._write("create_label", name, color, description)
        self.labels.add(name)
        return {"name": name}

    def create_issue(self, title, body, labels, milestone_title=None, type_name=None):
        self._write("create_issue", title, body, labels, milestone_title, type_name)
        if milestone_title is not None and milestone_title not in self.milestones:
            raise RuntimeError("unknown milestone")
        number = self.next_number
        self.next_number += 1
        self.issues[number] = {
            "number": number,
            "id": 1000 + number,
            "title": title,
            "body": body,
            "url": f"https://github.com/{self.repository}/issues/{number}",
            "labels": list(labels),
            "milestone": milestone_title,
            "parent": None,
            "blocked_by": [],
            "state": "OPEN",
        }
        return {"number": number, "id": 1000 + number, "html_url": self.issues[number]["url"]}

    def add_sub_issue(self, parent_number, child_database_id):
        self._write("add_sub_issue", parent_number, child_database_id)
        for issue in self.issues.values():
            if issue["id"] == child_database_id:
                issue["parent"] = parent_number
                return
        raise RuntimeError("unknown child")

    def add_blocked_by(self, issue_number, blocker_database_id):
        self._write("add_blocked_by", issue_number, blocker_database_id)
        blocker = next(n for n, issue in self.issues.items() if issue["id"] == blocker_database_id)
        self.issues[issue_number]["blocked_by"].append(blocker)

    def update_issue(self, number, title=None, body=None, labels=None, milestone_title=None):
        self._write("update_issue", number, title, body, labels, milestone_title)
        issue = self.issues[number]
        if title is not None:
            issue["title"] = title
        if body is not None:
            issue["body"] = body
        if labels is not None:
            issue["labels"] = list(labels)
        if milestone_title is not None:
            issue["milestone"] = milestone_title


if __name__ == "__main__":
    sys.exit(main())
