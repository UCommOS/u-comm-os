"""Synthetic backlog seed and helpers for the unit tests.

The shape mirrors ``docs/backlog/backlog.json``; the content is invented, so no
text from the planning pack is copied into the tests.
"""
from __future__ import annotations

import copy

REPOSITORY = "example/org-repo"


def story(sid, title, parent, epic, deps, milestone, risk, priority, area, *, research=False, required=True):
    return {
        "id": sid,
        "type": "story",
        "title": title,
        "parent": parent,
        "epic": epic,
        "area": area,
        "milestone": milestone,
        "priority": priority,
        "dependencies": list(deps),
        "risk": risk,
        "objective": f"As a contributor, I need to {title.lower()} so the capability is verifiable.",
        "scope": f"{title}. No unrelated implementation.",
        "out_of_scope": "Other stories, unsupported hardware, unrelated rewrites.",
        "acceptance": f"Acceptance evidence for {title}.",
        "testing": f"Testing evidence for {title}.",
        "definition_of_done": "See docs/08-github-project.md; linked PR or accepted research report.",
        "status": "Backlog",
        "research": research,
        "required": required,
    }


def make_seed():
    """A valid seed with 2 epics, 2 features and 5 stories."""
    return {
        "schema_version": 1,
        "repository": REPOSITORY,
        "project_number": 1,
        "status": "planned",
        "milestone_gates": {"M0": "S00.01.02", "M1": "S01.01.02"},
        "epics": [
            {"id": "E00", "type": "epic", "title": "Alpha", "area": "Foundation", "milestone": "M0", "priority": "P0"},
            {"id": "E01", "type": "epic", "title": "Beta", "area": "Platform", "milestone": "M1", "priority": "P1"},
        ],
        "features": [
            {"id": "F00.01", "type": "feature", "title": "First", "parent": "E00", "area": "Foundation", "milestone": "M0", "priority": "P0"},
            {"id": "F01.01", "type": "feature", "title": "Second", "parent": "E01", "area": "Platform", "milestone": "M1", "priority": "P1"},
        ],
        "stories": [
            story("S00.01.01", "Start", "F00.01", "E00", [], "M0", "R2", "P0", "Foundation"),
            story("S00.01.02", "Gate", "F00.01", "E00", ["S00.01.01"], "M0", "R1", "P0", "Foundation"),
            story("S01.01.01", "Build", "F01.01", "E01", ["S00.01.02"], "M1", "R2", "P1", "Platform"),
            story("S01.01.02", "Test", "F01.01", "E01", ["S01.01.01", "S00.01.01"], "M1", "R2", "P1", "Platform"),
            story("S01.02.01", "Research", "F01.01", "E01", ["S01.01.01"], "M1", "R2", "P2", "Platform", research=True, required=False),
        ],
        "dependency_waves": [["S00.01.01"], ["S00.01.02"], ["S01.01.01"], ["S01.01.02", "S01.02.01"]],
    }


def empty_seed():
    seed = make_seed()
    seed["milestone_gates"] = {}
    seed["epics"] = []
    seed["features"] = []
    seed["stories"] = []
    seed["dependency_waves"] = []
    return seed


def populated(seed, backlog):
    """Return ``(snapshot, id_map)``: the live state and the map the importer would
    have written after a complete import of ``seed``, built without any sync code.

    Issue numbers follow the creation order: epics, features, stories (topological).
    """
    from ucomm_backlog import model, render, reconcile

    numbers = {}
    issues = []
    order = model.creation_order(backlog)
    for offset, rec in enumerate(order, start=1):
        numbers[rec["id"]] = offset
    gates = {m: sid for m, sid in seed["milestone_gates"].items()}
    for rec in order:
        body = render.issue_body(rec, numbers, backlog)
        issues.append(
            {
                "number": numbers[rec["id"]],
                "id": 1000 + numbers[rec["id"]],
                "title": render.issue_title(rec),
                "body": body,
                "url": f"https://github.com/{backlog.repository}/issues/{numbers[rec['id']]}",
                "labels": reconcile.labels_for(rec, gates, type_mode="labels"),
                "milestone": reconcile.milestone_title(rec["milestone"]),
                "parent": numbers[rec["parent"]] if rec.get("parent") else None,
                "blocked_by": [numbers[d] for d in rec.get("dependencies", [])],
                "state": "OPEN",
            }
        )
    snapshot = reconcile.Snapshot(
        repository=backlog.repository,
        taken_at="2026-12-16T00:00:00Z",
        issues=issues,
        labels=sorted({label for issue in issues for label in issue["labels"]}),
        milestones={
            reconcile.milestone_title(m): i + 1
            for i, m in enumerate(sorted({rec["milestone"] for rec in order}))
        },
    )
    items = {}
    for rec, issue in zip(order, issues):
        items[rec["id"]] = {
            "issue_number": issue["number"],
            "issue_id": issue["id"],
            "url": issue["url"],
            "title": issue["title"],
            "managed_sha256": render.sha256_text(render.extract_managed(issue["body"])),
            "labels": issue["labels"],
            "milestone": rec["milestone"],
            "project_item_id": None,
            "written_at": "2026-12-16T00:00:00Z",
        }
    id_map = {
        "schema_version": 1,
        "repository": backlog.repository,
        "project_number": seed.get("project_number"),
        "backlog_sha256": backlog.sha256,
        "generated_at": "2026-12-16T00:00:00Z",
        "items": items,
    }
    return snapshot, id_map


def clone(doc):
    return copy.deepcopy(doc)
