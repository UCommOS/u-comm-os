"""Execute an approved plan serially, paced and journaled, and keep the ID → issue map.

Every write is skipped when live state already shows it, so an interrupted run is
resumed by running the same approved plan again — nothing is ever created twice.
A create whose answer is lost is resolved from live state before it is repeated.
"""
from __future__ import annotations

import errno
import fcntl
import json
import os
import tempfile
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

from . import model, reconcile, render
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
# Waits before each re-read that resolves a create whose answer was lost.
RECOVERY_DELAYS = (5.0, 30.0, 60.0)
LINK_RECOVERY_DELAY = 5.0


class Refused(Exception):
    """The approval is missing, or the plan must not run (exit code 2)."""


class ApplyError(Exception):
    """An API call failed and could not be resolved; the run is safe to repeat (exit code 3)."""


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
    written: dict = field(default_factory=dict)    # operation → count performed
    skipped: dict = field(default_factory=dict)    # operation → count already present
    recovered: dict = field(default_factory=dict)  # operation → count resolved from live state
    map_path: str = None
    journal_path: str = None


@contextmanager
def _single_run(lock_path):
    """Hold an exclusive lock for the whole run: two applies at once would both
    decide from a snapshot taken before the other's writes."""
    if lock_path is None:
        yield
        return
    Path(lock_path).parent.mkdir(parents=True, exist_ok=True)
    with open(lock_path, "a+") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno in (errno.EACCES, errno.EAGAIN):
                raise Refused("apply refused: another apply is already running") from exc
            raise
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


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


def _referenced_ids(operations) -> set:
    ids = set()
    for op in operations:
        ids.add(op["id"])
        for key in ("parent", "blocker"):
            if op["args"].get(key):
                ids.add(op["args"][key])
    return ids


def _describe(plan) -> str:
    parts = []
    for name, key in (("ambiguous", "ambiguous"), ("review", "review"), ("conflict", "conflicts")):
        entries = getattr(plan, key)
        if entries:
            parts.append(f"{name}: " + ", ".join(entry["id"] for entry in entries))
    return "; ".join(parts)


def _create_answer_lost(exc) -> bool:
    """A milestone or label create may be recovered when its answer was lost or
    GitHub says the name already exists (the first attempt may have gone through)."""
    return exc.outcome_unknown or exc.status == 422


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
    sleeper=time.sleep,
    lock_path=None,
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

    journal = journal or Journal()
    lock = lock_path if lock_path is not None else (journal.path.parent / "apply.lock" if journal.path else None)
    with _single_run(str(lock) if lock else None):
        return _run(plan, backlog, client, only, journal, pacer or Pacer(), map_path, sleeper)


def _run(plan, backlog, client, only, journal, pacer, map_path, sleeper) -> ApplyResult:
    scope_ops = ISSUE_SCOPE_OPS if only == "issues" else PROJECT_SCOPE_OPS
    operations = [op for op in plan.operations if op["op"] in scope_ops]
    result = ApplyResult(map_path=str(map_path) if map_path else None, journal_path=str(journal.path) if journal.path else None)
    by_id = model.index(backlog)
    journal.record(op="apply_start", id=None, plan_sha256=plan.sha256(), backlog_sha256=backlog.sha256, scope=only)

    def snapshot():
        try:
            return client.snapshot()
        except Exception as exc:  # gh errors and anything the transport raises
            raise ApplyError(f"cannot read {plan.repository}: {exc}") from exc

    # ---- live state ------------------------------------------------------------
    live = snapshot()
    marked = live.by_marker()
    for rid in sorted(_referenced_ids(operations)):
        if len(marked.get(rid, [])) > 1:
            raise Refused(f"apply refused: {rid} now matches several issues; build a new plan")

    if map_path and Path(map_path).exists():
        id_map = load_map(map_path)
        if id_map.get("repository") != plan.repository:
            raise Refused("apply refused: the ID map on disk belongs to another repository")
    else:
        id_map = new_map(backlog)

    # The approved plan relied on what live state was when it was built (for
    # example: "the importer wrote the current body"). Decide again on this
    # snapshot and refuse when anything done in the meantime is in the way.
    try:
        current = reconcile.build_plan(backlog, live, id_map=id_map, type_mode=plan.issue_type_mode)
    except ValueError as exc:
        raise Refused(f"apply refused: {exc}") from exc
    if current.has_blocking_findings:
        raise Refused(f"apply refused: live state changed since the plan was approved ({_describe(current)}); build a new plan")
    approved_updates = {(op["op"], op["id"]): op["args"] for op in operations if op["op"].startswith("update_issue")}
    for key, args in approved_updates.items():
        now = next((op["args"] for op in current.operations if (op["op"], op["id"]) == key), None)
        if now is not None and now != args:
            raise Refused(f"apply refused: the approved update {key[0]} {key[1]} no longer matches live state; build a new plan")

    state, numbers, ids = {}, {}, {}
    labels_live = set(live.labels)
    milestones_live = dict(live.milestones)

    def adopt_state(snap):
        state.clear()
        numbers.clear()
        ids.clear()
        for rid, issues in snap.by_marker().items():
            if len(issues) == 1:
                track(issues[0])

    def track(issue):
        rid = render.marker_id(issue["body"])
        state[rid] = {"number": issue["number"], "id": issue["id"], "parent": issue["parent"], "blocked_by": list(issue["blocked_by"]), "issue": dict(issue)}
        numbers[rid] = issue["number"]
        ids[rid] = issue["id"]

    def refresh():
        nonlocal labels_live, milestones_live
        snap = snapshot()
        adopt_state(snap)
        labels_live, milestones_live = set(snap.labels), dict(snap.milestones)

    adopt_state(live)

    def save_map():
        if map_path:
            write_map(map_path, id_map)

    def skip(op, reason):
        _bump(result.skipped, op["op"])
        journal.record(op=op["op"], id=op["id"], status="skipped", reason=reason)

    def fail(op, exc):
        journal.record(op=op["op"], id=op["id"], status="error", error=str(exc))
        raise ApplyError(f"{op['op']} {op['id']}: {exc}") from exc

    def perform(op, action, recover=None, recoverable=None):
        """Pace, call, journal. A failure stops the run unless ``recover`` resolves
        it from live state (a create or link whose answer was lost); ``recover``
        returns ``(outcome, recovered)``."""
        pacer.wait()
        try:
            outcome = action()
        except GhError as exc:
            if recover is None or (recoverable is not None and not recoverable(exc)):
                fail(op, exc)
            journal.record(op=op["op"], id=op["id"], status="unknown", error=str(exc))
            outcome, recovered = recover(exc)
            if recovered:
                _bump(result.recovered, op["op"])
                return outcome
        except Exception as exc:  # anything unexpected: journal it, stop, let a re-run resume
            fail(op, exc)
        _bump(result.written, op["op"])
        journal.record(op=op["op"], id=op["id"], status="ok", result=outcome)
        return outcome

    def require(rid):
        if rid not in state:
            raise Refused(f"{rid}: the issue disappeared or became ambiguous since the plan was approved; build a new plan")
        return state[rid]

    def resolve_create(op, repeat, find, what, adopt=None):
        """A create's answer was lost. Re-read before repeating: take over what
        exists, refuse on duplicates, repeat only when nothing was created.
        Returns ``(outcome, recovered)``."""
        for delay in RECOVERY_DELAYS:
            sleeper(delay)
            found = find()
            if len(found) == 1:
                if adopt:
                    adopt(found[0])
                journal.record(op=op["op"], id=op["id"], status="recovered", result={"recovered": found[0]})
                return {"recovered": True}, True
            if len(found) > 1:
                raise Refused(
                    f"apply refused: {len(found)} {what}s answer to {op['id']} after an interrupted create; "
                    "remove the extra ones by hand, then build a new plan"
                )
            try:
                return repeat(), False
            except GhError as exc:
                if not exc.outcome_unknown:
                    raise
                journal.record(op=op["op"], id=op["id"], status="unknown", error=str(exc))
        raise ApplyError(f"{op['op']} {op['id']}: the outcome is still unknown after {len(RECOVERY_DELAYS)} re-reads; re-run the same command")

    def resolve_link(op, present, exc):
        """A link call failed after its retries, or GitHub answered 422. Re-read:
        if the link is there now, the first attempt went through."""
        sleeper(LINK_RECOVERY_DELAY)
        refresh()
        if present():
            journal.record(op=op["op"], id=op["id"], status="recovered", result={})
            return {"recovered": True}, True
        fail(op, exc)

    # ---- issues ----------------------------------------------------------------
    def create_issue_once(op, record):
        body = render.issue_body(record, numbers, backlog)
        created = client.create_issue(
            op["args"]["title"], body, op["args"]["labels"], milestone_title=op["args"]["milestone"], type_name=op["args"]["type_name"]
        )
        track({"number": created["number"], "id": created["id"], "title": op["args"]["title"], "body": body, "labels": list(op["args"]["labels"]),
               "url": created["html_url"], "parent": None, "blocked_by": []})
        id_map["items"][record["id"]] = _item(
            {"number": created["number"], "id": created["id"], "url": created["html_url"], "title": op["args"]["title"], "labels": op["args"]["labels"]},
            record,
            render.sha256_text(render.extract_managed(body)),
        )
        id_map["items"][record["id"]]["written_at"] = now_iso()
        id_map["generated_at"] = now_iso()
        save_map()
        return {"issue_number": created["number"]}

    def adopt_existing(record, issue):
        """Take over an issue that exists (from an earlier or an interrupted run)."""
        track(issue)
        managed = render.render_managed(record, backlog, numbers)
        # The live region becomes the baseline only when it is exactly what the
        # seed renders now; anything else stays unknown and is reported as a conflict later.
        baseline = render.sha256_text(managed) if render.extract_managed(issue["body"]) == managed else None
        item = id_map["items"].get(record["id"])
        if item is None or item.get("managed_sha256") is None:
            id_map["items"][record["id"]] = _item(issue, record, baseline)

    def issues_marked(rid):
        return [issue for issue in snapshot().issues if render.marker_id(issue["body"]) == rid]

    # ---- main loop -------------------------------------------------------------
    for op in operations:
        kind, rid, args = op["op"], op["id"], op["args"]
        if kind == "create_milestone":
            title = args["title"]
            if title in milestones_live:
                skip(op, f"milestone exists (#{milestones_live[title]})")
                continue

            def repeat_milestone(op=op):
                created = client.create_milestone(op["args"]["title"], op["args"]["description"])
                milestones_live[op["args"]["title"]] = created["number"]
                return {"milestone_number": created["number"]}

            def find_milestones(op=op):
                return [{"title": title} for title in client.milestone_titles() if title == op["args"]["title"]]

            def recover_milestone(exc, op=op, repeat=repeat_milestone, find=find_milestones):
                return resolve_create(op, repeat, find, "milestone")

            perform(op, repeat_milestone, recover=recover_milestone, recoverable=_create_answer_lost)
        elif kind == "create_label":
            if args["name"] in labels_live:
                skip(op, "label exists")
                continue

            def repeat_label(op=op):
                created = client.create_label(op["args"]["name"], op["args"]["color"], op["args"]["description"])
                labels_live.add(created["name"])
                return {"label": created["name"]}

            def find_labels(op=op):
                return [{"name": name} for name in client.list_labels() if name == op["args"]["name"]]

            def recover_label(exc, op=op, repeat=repeat_label, find=find_labels):
                return resolve_create(op, repeat, find, "label")

            perform(op, repeat_label, recover=recover_label, recoverable=_create_answer_lost)
        elif kind == "create_issue":
            record = by_id[rid]
            if render.issue_title(record) != args["title"]:
                raise Refused(f"apply refused: the plan and the seed disagree on the title of {rid}")
            if rid in state:
                skip(op, f"issue #{state[rid]['number']} exists")
                adopt_existing(record, state[rid]["issue"])
                continue

            def repeat_issue(op=op, record=record):
                return create_issue_once(op, record)

            def find_issues(record=record):
                return issues_marked(record["id"])

            def adopt_found(issue, record=record):
                adopt_existing(record, issue)
                save_map()

            def recover_issue(exc, op=op, repeat=repeat_issue, find=find_issues, adopt=adopt_found):
                return resolve_create(op, repeat, find, "issue", adopt=adopt)

            # GitHub does not deduplicate issue titles or markers: a lost answer is
            # resolved from live state, and only an unknown outcome may be recovered.
            perform(op, repeat_issue, recover=recover_issue, recoverable=lambda exc: exc.outcome_unknown)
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

                def update_body(entry=entry, managed=managed):
                    client.update_issue(entry["number"], body=render.merge_managed(entry["issue"]["body"], managed))
                    return {"managed_sha256": render.sha256_text(managed)}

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
            require(rid)
            require(args["parent"])

            def linked(rid=rid, args=args):
                return state[rid]["parent"] == state[args["parent"]]["number"]

            if linked():
                skip(op, f"already a sub-issue of #{state[args['parent']]['number']}")
            else:

                def link(rid=rid, args=args):
                    client.add_sub_issue(state[args["parent"]]["number"], state[rid]["id"])
                    return {"parent": state[args["parent"]]["number"]}

                def recover_link(exc, op=op, linked=linked):
                    return resolve_link(op, linked, exc)

                perform(op, link, recover=recover_link)
                state[rid]["parent"] = state[args["parent"]]["number"]
        elif kind == "add_blocked_by":
            require(rid)
            require(args["blocker"])

            def linked(rid=rid, args=args):
                return state[args["blocker"]]["number"] in state[rid]["blocked_by"]

            if linked():
                skip(op, f"already blocked by #{state[args['blocker']]['number']}")
            else:

                def link(rid=rid, args=args):
                    client.add_blocked_by(state[rid]["number"], state[args["blocker"]]["id"])
                    return {"blocker": state[args["blocker"]]["number"]}

                def recover_link(exc, op=op, linked=linked):
                    return resolve_link(op, linked, exc)

                perform(op, link, recover=recover_link)
                state[rid]["blocked_by"].append(state[args["blocker"]]["number"])

    id_map["backlog_sha256"] = backlog.sha256
    id_map["generated_at"] = now_iso()
    save_map()
    return result
