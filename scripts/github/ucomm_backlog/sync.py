"""Execute an approved plan serially, paced and journaled, and keep the ID → issue map.

Every write is skipped when live state already shows it, so an interrupted run is
resumed by running the same approved plan again — nothing is ever created twice.
"""
from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from . import model, render
from .gh import GhError, Pacer, now_iso, validate_sha256

SCHEMA_VERSION = 1
SCOPES = ("issues", "project")
ISSUE_SCOPE_OPS = frozenset(
    {
        "create_milestone", "create_label", "create_issue", "update_issue_title", "update_issue_body",
        "update_issue_labels", "update_issue_milestone", "add_sub_issue", "add_blocked_by",
    }
)
PROJECT_SCOPE_OPS = frozenset({"add_project_item", "edit_project_field"})


class Refused(Exception):
    """The approval is missing, or the plan must not run (exit code 2)."""


class ApplyError(Exception):
    """An API call failed after bounded retries; the run is safe to repeat (exit code 3)."""


class MapError(ValueError):
    """The ID map on disk is not a map written by this tool."""


class Journal:
    """Append-only JSON-lines record of every attempted write."""

    def __init__(self, path=None, on_event=None):
        self.path = Path(path) if path else None
        self.entries = []
        self._on_event = on_event

    def record(self, **entry):
        entry.setdefault("at", now_iso())
        self.entries.append(entry)
        if self._on_event:
            self._on_event(entry)
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry, sort_keys=True, ensure_ascii=False) + "\n")


@dataclass
class ApplyResult:
    written: dict = field(default_factory=dict)   # operation → count performed
    skipped: dict = field(default_factory=dict)   # operation → count already present
    map_path: str = None
    journal_path: str = None


def new_map(backlog) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "repository": backlog.repository,
        "project_number": backlog.project_number,
        "backlog_sha256": backlog.sha256,
        "generated_at": None,
        "items": {},
    }


def write_map(path, doc) -> None:
    """Write the map atomically (temporary file in the same directory, then rename)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    handle, temporary = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except BaseException:
        os.unlink(temporary)
        raise


def load_map(path) -> dict:
    path = Path(path)
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise MapError(f"{path}: cannot read the ID map: {exc}") from exc
    if not isinstance(doc, dict) or doc.get("schema_version") != SCHEMA_VERSION or not isinstance(doc.get("items"), dict):
        raise MapError(f"{path}: not an ID map written by this tool (schema_version {SCHEMA_VERSION})")
    for rid, item in doc["items"].items():
        if not isinstance(item, dict) or isinstance(item.get("issue_number"), bool) or not isinstance(item.get("issue_number"), int):
            raise MapError(f"{path}: item {rid!r} has no issue_number")
    return doc


def _bump(counter, key):
    counter[key] = counter.get(key, 0) + 1


def _item(issue, record, managed_sha) -> dict:
    return {
        "issue_number": issue["number"],
        "issue_id": issue["id"],
        "url": issue.get("url"),
        "title": issue["title"],
        "managed_sha256": managed_sha,
        "labels": list(issue["labels"]),
        "milestone": record["milestone"] if record else None,
        "project_item_id": None,
        "written_at": None,
    }


def apply(
    plan,
    approved_sha,
    backlog,
    client,
    *,
    only="issues",
    journal=None,
    pacer=None,
    map_path=None,
) -> ApplyResult:
    """Run ``plan`` against GitHub through ``client``.

    ``approved_sha`` is the sha256 the maintainer approved for exactly this plan;
    the seed must be the one the plan was built from. Any doubt raises
    :class:`Refused` before the first write.
    """
    if only not in SCOPES:
        raise ValueError(f"only must be one of {SCOPES}")
    try:
        approved = validate_sha256(approved_sha)
    except ValueError as exc:
        raise Refused(f"apply refused: {exc}") from exc
    if plan.has_blocking_findings:
        raise Refused("apply refused: the plan has ambiguous matches, conflicts or items for review")
    actual = plan.sha256()
    if approved != actual:
        raise Refused(f"apply refused: the approved plan sha256 {approved} does not match this plan ({actual})")
    if plan.backlog_sha256 != backlog.sha256:
        raise Refused(f"apply refused: the plan was built from seed {plan.backlog_sha256}, the seed file is {backlog.sha256}")
    seed_errors = model.validate(backlog)
    if seed_errors:
        raise Refused("apply refused: the seed is invalid: " + "; ".join(seed_errors[:3]))
    if getattr(client, "repository", None) != plan.repository:
        raise Refused(f"apply refused: the client targets {getattr(client, 'repository', None)!r}, the plan {plan.repository!r}")

    scope_ops = ISSUE_SCOPE_OPS if only == "issues" else PROJECT_SCOPE_OPS
    operations = [op for op in plan.operations if op["op"] in scope_ops]
    journal = journal or Journal()
    pacer = pacer or Pacer()
    result = ApplyResult(map_path=str(map_path) if map_path else None, journal_path=str(journal.path) if journal.path else None)

    # Live state: id → {number, id, parent, blocked_by, issue}; only unambiguous markers count.
    try:
        snapshot = client.snapshot()
    except Exception as exc:  # gh errors and anything the transport raises
        raise ApplyError(f"cannot read {plan.repository}: {exc}") from exc
    by_marker = snapshot.by_marker()
    state = {}
    for rid, issues in by_marker.items():
        if len(issues) == 1:
            issue = issues[0]
            state[rid] = {"number": issue["number"], "id": issue["id"], "parent": issue["parent"], "blocked_by": list(issue["blocked_by"]), "issue": issue}
    numbers = {rid: entry["number"] for rid, entry in state.items()}
    ids = {rid: entry["id"] for rid, entry in state.items()}

    by_id = model.index(backlog)
    for op in operations:
        if op["op"] == "create_issue" and len(by_marker.get(op["id"], [])) > 1:
            raise Refused(f"apply refused: {op['id']} now matches several issues; build a new plan")

    if map_path and Path(map_path).exists():
        id_map = load_map(map_path)
        if id_map.get("repository") != plan.repository:
            raise Refused("apply refused: the ID map on disk belongs to another repository")
    else:
        id_map = new_map(backlog)

    def save_map():
        if map_path:
            write_map(map_path, id_map)

    def remember(rid, issue, managed_sha):
        record = by_id[rid]
        item = _item(issue, record, managed_sha)
        item["written_at"] = now_iso()
        id_map["items"][rid] = item
        id_map["generated_at"] = now_iso()
        save_map()

    def skip(op, reason):
        _bump(result.skipped, op["op"])
        journal.record(op=op["op"], id=op["id"], status="skipped", reason=reason)

    def perform(op, action):
        """Pace, call, journal. Any failure stops the run; re-running resumes."""
        pacer.wait()
        try:
            outcome = action()
        except Exception as exc:
            journal.record(op=op["op"], id=op["id"], status="error", error=str(exc))
            raise ApplyError(f"{op['op']} {op['id']}: {exc}") from exc
        _bump(result.written, op["op"])
        journal.record(op=op["op"], id=op["id"], status="ok", result=outcome)
        return outcome

    def require(rid):
        entry = state.get(rid)
        if entry is None:
            raise Refused(f"{rid}: the issue disappeared or became ambiguous since the plan was approved; build a new plan")
        return entry

    for op in operations:
        kind, rid, args = op["op"], op["id"], op["args"]
        if kind == "create_milestone":
            title = args["title"]
            if title in snapshot.milestones:
                skip(op, f"milestone exists (#{snapshot.milestones[title]})")
            else:
                perform(op, lambda title=title, args=args: client.create_milestone(title, args["description"]))
        elif kind == "create_label":
            if args["name"] in snapshot.labels:
                skip(op, "label exists")
            else:
                perform(op, lambda args=args: client.create_label(args["name"], args["color"], args["description"]))
        elif kind == "create_issue":
            record = by_id[rid]
            if render.issue_title(record) != args["title"]:
                raise Refused(f"apply refused: the plan and the seed disagree on the title of {rid}")
            if rid in state:
                skip(op, f"issue #{state[rid]['number']} exists")
                id_map["items"].setdefault(rid, _item(state[rid]["issue"], record, None))
            else:

                def create(record=record, args=args, rid=rid):
                    body = render.issue_body(record, numbers, backlog)
                    created = client.create_issue(
                        args["title"], body, args["labels"], milestone_title=args["milestone"], type_name=args["type_name"]
                    )
                    state[rid] = {"number": created["number"], "id": created["id"], "parent": None, "blocked_by": []}
                    numbers[rid] = created["number"]
                    ids[rid] = created["id"]
                    managed_sha = render.sha256_text(render.extract_managed(body))
                    remember(rid, {"number": created["number"], "id": created["id"], "url": created["html_url"], "title": args["title"], "labels": args["labels"]}, managed_sha)
                    return {"issue_number": created["number"]}

                perform(op, create)
        elif kind == "update_issue_title":
            entry = require(rid)
            if entry["issue"]["title"] == args["title"]:
                skip(op, "title already current")
            else:
                perform(op, lambda entry=entry, args=args: client.update_issue(entry["number"], title=args["title"]))
                id_map["items"].setdefault(rid, _item(entry["issue"], by_id[rid], None))["title"] = args["title"]
                save_map()
        elif kind == "update_issue_body":
            entry = require(rid)
            managed = render.render_managed(by_id[rid], backlog, numbers)
            if render.extract_managed(entry["issue"]["body"]) == managed:
                skip(op, "body already current")
            else:

                def update_body(entry=entry, managed=managed, rid=rid):
                    body = render.merge_managed(entry["issue"]["body"], managed)
                    client.update_issue(entry["number"], body=body)
                    return {"body_sha256": render.sha256_text(managed)}

                perform(op, update_body)
                id_map["items"].setdefault(rid, _item(entry["issue"], by_id[rid], None))["managed_sha256"] = render.sha256_text(managed)
                save_map()
        elif kind == "update_issue_labels":
            entry = require(rid)
            add = [label for label in args["add"] if label not in entry["issue"]["labels"]]
            if not add:
                skip(op, "labels already present")
            else:
                perform(op, lambda entry=entry, add=add: client.update_issue(entry["number"], labels=sorted(set(entry["issue"]["labels"]) | set(add))))
        elif kind == "update_issue_milestone":
            entry = require(rid)
            if entry["issue"]["milestone"] == args["milestone"]:
                skip(op, "milestone already set")
            else:
                perform(op, lambda entry=entry, args=args: client.update_issue(entry["number"], milestone_title=args["milestone"]))
        elif kind == "add_sub_issue":
            child, parent = require(rid), require(args["parent"])
            if child["parent"] == parent["number"]:
                skip(op, f"already a sub-issue of #{parent['number']}")
            else:
                perform(op, lambda child=child, parent=parent: client.add_sub_issue(parent["number"], child["id"]))
                child["parent"] = parent["number"]
        elif kind == "add_blocked_by":
            blocked, blocker = require(rid), require(args["blocker"])
            if blocker["number"] in blocked["blocked_by"]:
                skip(op, f"already blocked by #{blocker['number']}")
            else:
                perform(op, lambda blocked=blocked, blocker=blocker: client.add_blocked_by(blocked["number"], blocker["id"]))
                blocked["blocked_by"].append(blocker["number"])
    return result
