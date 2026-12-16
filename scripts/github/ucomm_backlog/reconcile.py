"""Reconcile the seed with a snapshot of GitHub and build a reviewable plan.

Nothing here talks to GitHub. A plan is a plain document: the maintainer approves
its sha256, and ``sync.apply`` executes exactly those operations.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

from . import model, render
from .gh import Snapshot, validate_repo  # Snapshot is re-exported for callers
from .model import area_slug

SCHEMA_VERSION = 1
TYPE_MODES = ("labels", "native")
LABEL_FAMILIES = ("risk", "priority", "area", "type")
AREA_LABEL_COLOR = "c5def5"
OPERATIONS = (
    "create_milestone", "create_label", "create_issue",
    "update_issue_title", "update_issue_body", "update_issue_labels", "update_issue_milestone",
    "add_sub_issue", "add_blocked_by", "add_project_item", "edit_project_field",
)
LABEL_SPECS = {
    "risk:R0": ("c2e0c6", "Risk R0: documentation-only, non-policy typos"),
    "risk:R1": ("fbca04", "Risk R1: ordinary safe logic, isolated tests, non-privileged adapters"),
    "risk:R2": ("d93f0b", "Risk R2: boot, unsafe, security, parsers, dependencies, licensing, CI, merge policy"),
    "priority:P0": ("b60205", "Priority P0: initial dual objectives"),
    "priority:P1": ("d93f0b", "Priority P1: desktop compatibility"),
    "priority:P2": ("e99695", "Priority P2: mobile and expansion"),
    "research": ("bfdadc", "Research story: may conclude infeasible with accepted evidence"),
    "gate": ("5319e7", "Milestone acceptance gate"),
    "type:epic": ("0e8a16", "Backlog node type: epic"),
    "type:feature": ("84b6eb", "Backlog node type: feature"),
    "type:story": ("1d76db", "Backlog node type: story"),
}


def canonical_sha256(doc) -> str:
    """sha256 of a JSON document in canonical form (sorted keys, no whitespace)."""
    text = json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def oversized(backlog) -> list:
    """Records whose issue would exceed GitHub's limits. Bodies are measured with
    every link at its widest (a six-digit issue number), so a limit that holds
    here holds for the real issue."""
    problems = []
    widest = {record["id"]: 999999 for record in backlog.records()}
    for record in backlog.records():
        title = render.issue_title(record)
        if len(title) > render.MAX_TITLE:
            problems.append(f"{record['id']}: the title has {len(title)} characters, the limit is {render.MAX_TITLE}")
        overhead = len(render.MANAGED_START) + len(render.MANAGED_END) + len(render.MARKER_TEMPLATE.format(id=record["id"])) + 8
        size = len(render.render_managed(record, backlog, widest)) + overhead
        if size > render.MAX_BODY:
            problems.append(f"{record['id']}: the body has about {size} characters, the limit is {render.MAX_BODY}")
    return problems


def milestone_title(code) -> str:
    if code not in model.MILESTONE_TITLES:
        raise ValueError(f"unknown milestone {code!r}")
    return f"{code} {model.MILESTONE_TITLES[code]}"


def milestone_description(code, gates) -> str:
    gate = gates.get(code)
    return f"Gate: {gate}" if gate else "Gate: not defined in the seed"


def label_spec(label):
    """``(color, description)`` of a fixed managed label (area labels are built from the seed)."""
    spec = LABEL_SPECS.get(label)
    if not spec:
        raise ValueError(f"unknown managed label {label!r}")
    return spec


def labels_for(record, gates, type_mode="labels") -> list:
    """The managed labels of a record (order is stable; GitHub sorts by name)."""
    if type_mode not in TYPE_MODES:
        raise ValueError(f"issue type mode must be one of {TYPE_MODES}")
    labels = []
    if record["type"] == "story":
        labels.append(f"risk:{record['risk']}")
    labels.append(f"priority:{record['priority']}")
    labels.append(f"area:{area_slug(record['area'])}")
    if record["type"] == "story":
        if record.get("research"):
            labels.append("research")
        if record["id"] in gates.values():
            labels.append("gate")
    if type_mode == "labels":
        labels.append(f"type:{record['type']}")
    return labels


def _referenced_ids(record) -> list:
    """IDs whose issue numbers appear in the rendered body of ``record``."""
    if record["type"] == "story":
        return [record.get("epic"), record.get("parent"), *model.dependencies_of(record)]
    if record["type"] == "feature":
        return [record.get("parent")]
    return []


@dataclass
class Plan:
    """What the importer intends to do; ``operations`` is executed in order."""

    schema_version: int = SCHEMA_VERSION
    repository: str = ""
    backlog_sha256: str = ""
    snapshot_at: str = ""
    issue_type_mode: str = "labels"
    counts: dict = field(default_factory=dict)
    ambiguous: list = field(default_factory=list)
    review: list = field(default_factory=list)
    conflicts: list = field(default_factory=list)
    orphans: list = field(default_factory=list)
    operations: list = field(default_factory=list)

    def doc(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "repository": self.repository,
            "backlog_sha256": self.backlog_sha256,
            "snapshot_at": self.snapshot_at,
            "issue_type_mode": self.issue_type_mode,
            "counts": self.counts,
            "ambiguous": self.ambiguous,
            "review": self.review,
            "conflicts": self.conflicts,
            "orphans": self.orphans,
            "operations": self.operations,
        }

    def sha256(self) -> str:
        return canonical_sha256(self.doc())

    @property
    def has_blocking_findings(self) -> bool:
        return bool(self.ambiguous or self.review or self.conflicts)

    @classmethod
    def from_doc(cls, doc) -> "Plan":
        if not isinstance(doc, dict):
            raise ValueError("plan: expected a JSON object")
        expected = set(cls().doc())
        missing = sorted(expected - set(doc))
        unknown = sorted(set(doc) - expected)
        if missing or unknown:
            raise ValueError(f"plan keys do not match (missing {missing}, unknown {unknown})")
        if doc["schema_version"] != SCHEMA_VERSION:
            raise ValueError(f"plan: unsupported schema_version {doc['schema_version']!r}")
        for key in ("counts", "ambiguous", "review", "conflicts", "orphans", "operations"):
            if not isinstance(doc[key], list if key != "counts" else dict):
                raise ValueError(f"plan: {key} has the wrong type")
        for operation in doc["operations"]:
            if not isinstance(operation, dict) or set(operation) != {"op", "id", "args"}:
                raise ValueError(f"plan: malformed operation {operation!r}")
            if operation["op"] not in OPERATIONS or not isinstance(operation["args"], dict):
                raise ValueError(f"plan: malformed operation {operation!r}")
        return cls(**{key: doc[key] for key in expected})


def build_plan(backlog, snapshot, id_map=None, type_mode="labels") -> Plan:
    """Compare the seed with ``snapshot``; never decides anything on its own that a
    human should decide — ambiguous matches, conflicts and anything unusual go to
    ``review`` and block ``apply``."""
    errors = model.validate(backlog)
    if errors:
        raise ValueError("the seed is invalid: " + "; ".join(errors[:3]))
    too_large = oversized(backlog)
    if too_large:
        raise ValueError("the seed cannot be imported within GitHub's limits: " + "; ".join(too_large[:3]))
    validate_repo(backlog.repository)
    if snapshot.repository != backlog.repository:
        raise ValueError(f"the snapshot is of {snapshot.repository!r}, the seed names {backlog.repository!r}")

    by_id = model.index(backlog)
    gates = backlog.milestone_gates
    stored_items = (id_map or {}).get("items", {})
    plan = Plan(
        repository=backlog.repository,
        backlog_sha256=backlog.sha256,
        snapshot_at=snapshot.taken_at,
        issue_type_mode=type_mode,
    )
    operations = plan.operations

    # ---- milestones and labels -------------------------------------------------
    for code in sorted({record["milestone"] for record in backlog.records()}, key=model.MILESTONES.index):
        title = milestone_title(code)
        if title not in snapshot.milestones:
            operations.append(
                {"op": "create_milestone", "id": code, "args": {"title": title, "description": milestone_description(code, gates)}}
            )
    wanted_labels = sorted({label for record in backlog.records() for label in labels_for(record, gates, type_mode)})
    area_names = {area_slug(record["area"]): record["area"] for record in backlog.records()}
    for label in wanted_labels:
        if label not in snapshot.labels:
            color, description = (AREA_LABEL_COLOR, f"Area: {area_names[label[5:]]}") if label.startswith("area:") else label_spec(label)
            operations.append({"op": "create_label", "id": label, "args": {"name": label, "color": color, "description": description}})

    # ---- match every seed record against the snapshot ---------------------------
    by_marker = snapshot.by_marker()
    by_title_id = snapshot.by_title_id()
    existing, creates = {}, []
    for record in backlog.records():
        rid = record["id"]
        marked = by_marker.get(rid, [])
        titled = [issue for issue in by_title_id.get(rid, []) if issue not in marked]
        if len(marked) > 1 or (marked and titled) or len(titled) > 1:
            plan.ambiguous.append({"id": rid, "numbers": sorted(issue["number"] for issue in marked + titled)})
        elif len(marked) == 1:
            existing[rid] = marked[0]
        elif len(titled) == 1:
            plan.review.append(
                {
                    "id": rid,
                    "number": titled[0]["number"],
                    "reason": "title matches `[ID] Title` but the body has no ID marker",
                    "detail": "not adopted automatically: add the marker line or rename the issue",
                }
            )
        else:
            creates.append(record)
    create_ids = {record["id"] for record in creates}
    known_ids = set(by_id)
    plan.orphans = [
        {"id": rid, "number": issue["number"]}
        for rid, issues in sorted(by_marker.items())
        for issue in issues
        if rid not in known_ids
    ]

    # ---- issues that do not exist yet ------------------------------------------
    for record in model.creation_order(backlog):
        if record["id"] in create_ids:
            operations.append(
                {
                    "op": "create_issue",
                    "id": record["id"],
                    "args": {
                        "title": render.issue_title(record),
                        "labels": labels_for(record, gates, type_mode),
                        "milestone": milestone_title(record["milestone"]),
                        "type_name": render.ISSUE_TYPE_NAMES[record["type"]] if type_mode == "native" else None,
                    },
                }
            )

    # ---- issues that already exist ----------------------------------------------
    numbers = {rid: issue["number"] for rid, issue in existing.items()}
    for record in model.creation_order(backlog):
        rid = record["id"]
        issue = existing.get(rid)
        if issue is None:
            continue
        stored = stored_items.get(rid)
        wanted_title = render.issue_title(record)
        number = issue["number"]
        if issue["title"] != wanted_title:
            if stored and stored.get("title") == issue["title"]:
                operations.append({"op": "update_issue_title", "id": rid, "args": {"number": number, "title": wanted_title}})
            else:
                plan.review.append(
                    {
                        "id": rid, "number": number,
                        "reason": "the title differs from the seed and from the last title the importer wrote",
                        "detail": f"live {issue['title']!r}, seed {wanted_title!r}",
                    }
                )

        live_managed = render.extract_managed(issue["body"])
        if live_managed is None:
            plan.review.append({"id": rid, "number": number, "reason": "the issue has the ID marker but no managed region", "detail": ""})
        else:
            not_yet = [ref for ref in _referenced_ids(record) if ref and ref not in existing]
            if not_yet:
                operations.append(
                    {
                        "op": "update_issue_body", "id": rid,
                        "args": {"number": number, "reason": f"links to {', '.join(not_yet)}, which do not exist yet"},
                    }
                )
            else:
                wanted_managed = render.render_managed(record, backlog, numbers)
                if wanted_managed != live_managed:
                    if stored and stored.get("managed_sha256") == render.sha256_text(live_managed):
                        operations.append(
                            {
                                "op": "update_issue_body", "id": rid,
                                "args": {"number": number, "reason": "the seed changed since the importer wrote the body"},
                            }
                        )
                    else:
                        plan.conflicts.append(
                            {
                                "id": rid, "number": number,
                                "reason": "the managed region differs from both the seed and the last content the importer wrote",
                                "detail": "probably edited by hand inside the markers; merge by hand, then re-run",
                            }
                        )

        live_labels = set(issue["labels"])
        add_labels = []
        for label in labels_for(record, gates, type_mode):
            if label in live_labels:
                continue
            family = label.split(":", 1)[0] if ":" in label else label
            clash = [live for live in live_labels if live.startswith(f"{family}:")] if ":" in label else []
            if clash:
                plan.review.append(
                    {
                        "id": rid, "number": number,
                        "reason": f"label family {family} holds {', '.join(sorted(clash))}, the seed says {label}",
                        "detail": "labels are never removed or replaced automatically",
                    }
                )
            else:
                add_labels.append(label)
        if add_labels:
            operations.append(
                {"op": "update_issue_labels", "id": rid, "args": {"number": number, "add": add_labels, "keep": sorted(live_labels)}}
            )

        wanted_milestone = milestone_title(record["milestone"])
        if issue["milestone"] != wanted_milestone:
            if issue["milestone"] is None:
                operations.append({"op": "update_issue_milestone", "id": rid, "args": {"number": number, "milestone": wanted_milestone}})
            else:
                plan.review.append(
                    {
                        "id": rid, "number": number, "reason": "the milestone differs from the seed",
                        "detail": f"live {issue['milestone']!r}, seed {wanted_milestone!r}",
                    }
                )

        parent_id = record.get("parent")
        if parent_id:
            parent = existing.get(parent_id)
            if issue["parent"] is None and (parent is not None or parent_id in create_ids):
                operations.append({"op": "add_sub_issue", "id": rid, "args": {"parent": parent_id}})
            elif parent is not None and issue["parent"] != parent["number"]:
                plan.review.append(
                    {
                        "id": rid, "number": number,
                        "reason": f"the parent is issue #{issue['parent']}, the seed says {parent_id} (#{parent['number']})",
                        "detail": "sub-issue links are never changed automatically",
                    }
                )

        dependencies = model.dependencies_of(record)
        for dep in dependencies:
            blocker = existing.get(dep)
            if (blocker is not None and blocker["number"] not in issue["blocked_by"]) or (blocker is None and dep in create_ids):
                operations.append({"op": "add_blocked_by", "id": rid, "args": {"blocker": dep}})
        seed_blockers = {existing[dep]["number"] for dep in dependencies if dep in existing}
        for blocker_number in issue["blocked_by"]:
            if blocker_number in numbers.values() and blocker_number not in seed_blockers:
                plan.review.append(
                    {
                        "id": rid, "number": number,
                        "reason": f"blocked by issue #{blocker_number}, which the seed does not list",
                        "detail": "dependency links are never removed automatically",
                    }
                )

    # ---- links for issues created in this run ------------------------------------
    for record in model.creation_order(backlog):
        if record["id"] in create_ids and record.get("parent"):
            operations.append({"op": "add_sub_issue", "id": record["id"], "args": {"parent": record["parent"]}})
    for record in model.creation_order(backlog):
        if record["id"] in create_ids:
            for dep in model.dependencies_of(record):
                operations.append({"op": "add_blocked_by", "id": record["id"], "args": {"blocker": dep}})

    updates = sum(1 for operation in operations if operation["op"].startswith("update_issue"))
    plan.counts = {
        "milestones": sum(1 for op in operations if op["op"] == "create_milestone"),
        "labels": sum(1 for op in operations if op["op"] == "create_label"),
        "creates": sum(1 for op in operations if op["op"] == "create_issue"),
        "updates": updates,
        "sub_issue_links": sum(1 for op in operations if op["op"] == "add_sub_issue"),
        "blocked_by_links": sum(1 for op in operations if op["op"] == "add_blocked_by"),
        "project_adds": sum(1 for op in operations if op["op"] == "add_project_item"),
        "field_edits": sum(1 for op in operations if op["op"] == "edit_project_field"),
    }
    return plan
