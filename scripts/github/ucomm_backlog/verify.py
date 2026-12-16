"""Check the post-conditions of an import from live data only."""
from __future__ import annotations

from . import model, render
from .gh import now_iso
from .reconcile import labels_for, milestone_title


def run(backlog, snapshot, *, id_map=None, project=None, type_mode="labels") -> dict:
    """Compare the seed with ``snapshot``.

    ``project`` is ``None`` (not requested), ``{"status": "disabled", "reason": …}``
    or ``{"status": "checked", "items": n}``. The report is JSON-serialisable;
    ``ok`` is true only when there is not a single problem.
    """
    problems = []

    def problem(code, rid, detail):
        problems.append({"code": code, "id": rid, "detail": detail})

    seed_errors = model.validate(backlog)
    if seed_errors:
        for error in seed_errors:
            problem("invalid-seed", None, error)
        return _report(backlog, snapshot, problems, {"status": "not-applicable", "reason": "the seed is invalid"}, {})

    by_id = model.index(backlog)
    gates = backlog.milestone_gates
    by_marker = snapshot.by_marker()
    numbers = snapshot.number_by_id()
    marked = [issue for issue in snapshot.issues if render.marker_id(issue["body"])]
    parent_links_ok = dependencies_ok = dependency_links_ok = 0

    for record in model.creation_order(backlog):
        rid = record["id"]
        issues = by_marker.get(rid, [])
        if len(issues) > 1:
            problem("duplicate-marker", rid, f"issues #{', #'.join(str(i['number']) for i in issues)} carry the marker")
            continue
        if not issues:
            problem("missing-issue", rid, "no issue carries the marker")
            continue
        issue = issues[0]
        if issue["title"] != render.issue_title(record):
            problem("title-mismatch", rid, f"live {issue['title']!r}, seed {render.issue_title(record)!r}")
        missing = [label for label in labels_for(record, gates, type_mode) if label not in issue["labels"]]
        if missing:
            problem("label-missing", rid, ", ".join(missing))
        if issue["milestone"] != milestone_title(record["milestone"]):
            problem("milestone-mismatch", rid, f"live {issue['milestone']!r}, seed {milestone_title(record['milestone'])!r}")

        parent_id = record.get("parent")
        if parent_id:
            if parent_id in numbers and issue["parent"] == numbers[parent_id]:
                parent_links_ok += 1
            else:
                expected = f" (#{numbers[parent_id]})" if parent_id in numbers else ""
                problem("wrong-parent", rid, f"parent is #{issue['parent']}, expected {parent_id}{expected}")

        dependencies = model.dependencies_of(record)
        actual = set(issue["blocked_by"])
        complete = True
        for dep in dependencies:
            if dep not in numbers:
                complete = False
            elif numbers[dep] not in actual:
                complete = False
                problem("missing-dependency", rid, f"{dep} (#{numbers[dep]})")
            else:
                dependency_links_ok += 1
        unexpected = sorted(actual - {numbers[dep] for dep in dependencies if dep in numbers})
        for number in unexpected:
            complete = False
            problem("unexpected-dependency", rid, f"#{number} is not a dependency in the seed")
        if record["type"] == "story" and complete:
            dependencies_ok += 1

    extra = [issue for issue in marked if render.marker_id(issue["body"]) not in by_id]
    if len(marked) != len(by_id) or extra:
        detail = f"{len(marked)} issues carry a marker, the seed has {len(by_id)} records"
        if extra:
            detail += "; unknown ids: " + ", ".join(f"{render.marker_id(i['body'])} (#{i['number']})" for i in extra)
        problem("count-mismatch", None, detail)

    if id_map is not None:
        items = id_map.get("items", {})
        for rid in by_id:
            issue = by_marker.get(rid, [None])[0] if len(by_marker.get(rid, [])) == 1 else None
            item = items.get(rid)
            if item is None:
                problem("map-missing", rid, "the ID map has no entry")
            elif issue is not None and item.get("issue_number") != issue["number"]:
                problem("map-mismatch", rid, f"map says #{item.get('issue_number')}, live issue is #{issue['number']}")

    if project is None:
        section = {"status": "not-applicable", "reason": "Project verification was not requested"}
    elif project.get("status") == "disabled":
        section = {"status": "not-applicable", "reason": project.get("reason", "Project not readable")}
    elif project.get("status") == "checked":
        items = project.get("items", 0)
        section = {"status": "checked", "items": items, "expected": len(by_id)}
        if items != len(by_id):
            problem("project-item-missing", None, f"{items} of {len(by_id)} records are Project items")
    else:
        section = {"status": "not-applicable", "reason": f"unknown project status {project.get('status')!r}"}

    return _report(backlog, snapshot, problems, section, {
        "parent_links_ok": parent_links_ok,
        "dependencies_ok": dependencies_ok,            # stories whose dependencies are all linked
        "dependency_links_ok": dependency_links_ok,    # individual blocked-by links verified
    })


def _report(backlog, snapshot, problems, project_section, extra) -> dict:
    summary = {
        "records": len(backlog.records()),
        "epics": len(backlog.epics),
        "features": len(backlog.features),
        "stories": len(backlog.stories),
        "issues_with_marker": sum(1 for issue in snapshot.issues if render.marker_id(issue["body"])),
        **extra,
    }
    return {
        "ok": not problems,
        "checked_at": now_iso(),
        "repository": backlog.repository,
        "backlog_sha256": backlog.sha256,
        "summary": summary,
        "problems": problems,
        "project": project_section,
    }
