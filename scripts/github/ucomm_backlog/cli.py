"""Command line of the backlog importer: ``validate`` · ``plan`` · ``apply`` · ``verify``.

Exit codes: ``0`` ok · ``1`` invalid seed or plan · ``2`` refused (approval missing
or wrong, ambiguous match, conflict, item for review) · ``3`` API failure after
bounded retries, safe to re-run · ``4`` verification mismatch.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import model, reconcile, render, sync, verify
from .gh import GhClient, GhError, GhRunner, Pacer

EXIT_OK = 0
EXIT_INVALID = 1
EXIT_REFUSED = 2
EXIT_API_FAILURE = 3
EXIT_MISMATCH = 4
REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_BACKLOG = REPO_ROOT / "docs" / "backlog" / "backlog.json"
DEFAULT_MAP = REPO_ROOT / "docs" / "backlog" / "issue-map.json"
DEFAULT_STATE_DIR = REPO_ROOT / ".ucomm-backlog"
NATIVE_TYPE_NAMES = frozenset({"Epic", "Feature", "Story"})


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python3 -m ucomm_backlog", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)

    def with_backlog(sub):
        sub.add_argument("--backlog", default=str(DEFAULT_BACKLOG), help="seed file (default: docs/backlog/backlog.json)")
        return sub

    def with_map(sub):
        sub.add_argument("--map", default=str(DEFAULT_MAP), help="ID → issue map (default: docs/backlog/issue-map.json)")
        return sub

    def with_types(sub):
        sub.add_argument(
            "--issue-types", choices=("auto", "labels", "native"), default="auto",
            help="auto: use organisation issue types only when Epic, Feature and Story all exist",
        )
        return sub

    validate = with_backlog(commands.add_parser("validate", help="structural validation of the seed; no network"))
    plan = with_types(with_map(with_backlog(commands.add_parser("plan", help="dry run: reconcile the seed with GitHub and write a plan"))))
    plan.add_argument("--out", required=True, help="plan.json to write")
    plan.add_argument("--report", required=True, help="human-readable dry-run report (Markdown)")
    plan.add_argument("--project", action="store_true", help="also describe the GitHub Project part")

    apply = with_backlog(with_map(commands.add_parser("apply", help="execute an approved plan (paced, journaled, resumable)")))
    apply.add_argument("--plan", required=True, help="plan.json approved by the maintainer")
    apply.add_argument("--approved-plan-sha", required=True, help="sha256 of that plan, as printed by `plan`")
    apply.add_argument("--only", choices=sync.SCOPES, default="issues")
    apply.add_argument("--journal", help="JSON-lines journal (default: .ucomm-backlog/journal-<time>.jsonl)")

    verify = with_types(with_backlog(commands.add_parser("verify", help="post-conditions from live data")))
    verify.add_argument("--map", default=str(DEFAULT_MAP))
    verify.add_argument("--plan", help="the plan that was applied (checks it still matches the seed)")
    verify.add_argument("--project", action="store_true", help="also check Project membership")
    verify.add_argument("--out", required=True, help="verify.json to write")
    return parser


def _load_seed(path, tell_error):
    try:
        backlog = model.load(path)
    except model.SeedError as exc:
        tell_error(f"INVALID: {exc}")
        return None
    errors = model.validate(backlog)
    if errors:
        tell_error("INVALID seed:")
        tell_error("\n".join(f"  - {error}" for error in errors))
        return None
    return backlog


def _type_mode(client, requested, tell):
    if requested != "auto":
        return requested
    names = set(getattr(client, "org_issue_types", lambda: [])() or [])
    if NATIVE_TYPE_NAMES <= names:
        tell("issue types: the organisation has Epic, Feature and Story; using native issue types")
        return "native"
    tell("issue types: Epic/Feature/Story are not all configured; using type:* labels")
    return "labels"


def _project_status(client, backlog, snapshot):
    """Project membership, or why it cannot be read. Only a missing scope or an
    unreadable Project is reported as ``disabled``; any other failure propagates,
    so a transient error can never pass as "not applicable"."""
    try:
        item_numbers = client.project_item_numbers(backlog.project_number)
    except GhError as exc:
        text = str(exc).lower()
        unreadable = exc.status in (401, 403) or any(
            token in text for token in ("scope", "not accessible", "insufficient", "not readable", "not found")
        )
        if not unreadable:
            raise
        return {"status": "disabled", "reason": f"Project #{backlog.project_number} is not readable: {exc}"}
    marked = {issue["number"] for issue in snapshot.issues if render.marker_id(issue.get("body"))}
    return {"status": "checked", "items": len(marked & item_numbers)}


def _report_markdown(plan, backlog, snapshot, type_mode, project_note) -> str:
    by_id = model.index(backlog)
    lines = [
        "# ucomm_backlog — dry-run report",
        "",
        f"- Repository: `{plan.repository}`",
        f"- Seed sha256: `{plan.backlog_sha256}`",
        f"- Snapshot taken: {plan.snapshot_at} (issues {len(snapshot.issues)}, labels {len(snapshot.labels)}, milestones {len(snapshot.milestones)})",
        f"- Issue types: {type_mode}",
        "",
        "## Approval",
        "",
        "Nothing has been written. To execute exactly this plan:",
        "",
        f"    python3 -m ucomm_backlog apply --plan <plan.json> --approved-plan-sha {plan.sha256()}",
        "",
        "The hash is the sha256 of the plan file in canonical JSON form (sorted keys, no whitespace). Check it",
        "independently with this command, which gives the same result for any plan without control characters:",
        "",
        "    jq -cjS . plan.json | sha256sum",
        "",
    ]
    if project_note:
        lines += ["## Project", "", project_note, ""]
    counts = plan.counts
    lines += [
        "## Planned operations",
        "",
        "| Kind | Count |",
        "|---|---:|",
        f"| milestones | {counts['milestones']} |",
        f"| labels | {counts['labels']} |",
        f"| issues created | {counts['creates']} |",
        f"| issues updated | {counts['updates']} |",
        f"| sub-issue links | {counts['sub_issue_links']} |",
        f"| blocked-by links | {counts['blocked_by_links']} |",
        "",
    ]
    for title, key in (("Ambiguous matches", "ambiguous"), ("Needs review", "review"), ("Conflicts", "conflicts")):
        entries = getattr(plan, key)
        lines += [f"## {title}: {len(entries)}", ""]
        if entries:
            lines += ["| ID | issue | reason | detail |", "|---|---|---|---|"]
            lines += [f"| {e['id']} | {', '.join('#' + str(n) for n in e.get('numbers', [])) or '#' + str(e.get('number'))} | {e.get('reason', '')} | {e.get('detail', '')} |" for e in entries]
        lines.append("")
    if plan.orphans:
        lines += ["## Issues with a marker that is not in the seed (left untouched)", ""]
        lines += [f"- `{o['id']}` — #{o['number']}" for o in plan.orphans]
        lines.append("")
    milestones = [op for op in plan.operations if op["op"] == "create_milestone"]
    if milestones:
        lines += ["## Milestones", "", *[f"- `{op['args']['title']}` — {op['args']['description']}" for op in milestones], ""]
    labels = [op for op in plan.operations if op["op"] == "create_label"]
    if labels:
        lines += ["## Labels", "", "| label | colour | description |", "|---|---|---|"]
        lines += [f"| `{op['args']['name']}` | `{op['args']['color']}` | {op['args']['description']} |" for op in labels]
        lines.append("")
    creates = [op for op in plan.operations if op["op"] == "create_issue"]
    if creates:
        lines += ["## Issues to create", "", "| ID | title | milestone | labels |", "|---|---|---|---|"]
        lines += [
            f"| `{op['id']}` | {by_id[op['id']]['title']} | {op['args']['milestone']} | {', '.join(op['args']['labels'])} |"
            for op in creates
        ]
        lines.append("")
    shown = set()
    for record in backlog.records():
        if record["type"] in shown or record["id"] not in {op["id"] for op in creates}:
            continue
        shown.add(record["type"])
        lines += [f"## Sample body: {record['id']} ({record['type']})", "", "````markdown", render.issue_body(record, {}, backlog).rstrip(), "````", ""]
    return "\n".join(lines)


def main(argv=None, *, out=sys.stdout, err=sys.stderr, client=None, pacer=None) -> int:
    """``client`` and ``pacer`` exist for tests; in production both are built here."""
    args = build_parser().parse_args(argv)

    def tell(message):
        print(message, file=out, flush=True)

    def tell_error(message):
        print(message, file=err, flush=True)

    if args.command == "validate":
        backlog = _load_seed(args.backlog, tell_error)
        if backlog is None:
            return EXIT_INVALID
        for note in model.warnings(backlog):
            tell(f"warning: {note}")
        gates = backlog.milestone_gates
        stories = backlog.stories
        parent_links = sum(1 for r in backlog.records() if r.get("parent"))
        dependencies = sum(len(model.dependencies_of(s)) for s in stories)
        research = sum(1 for s in stories if s.get("research"))
        optional = sum(1 for s in stories if not s.get("required"))
        per_milestone = {m: sum(1 for s in stories if s["milestone"] == m) for m in model.MILESTONES}
        areas = sorted({r["area"] for r in backlog.records()})
        waves = model.compute_waves(backlog)
        tell(f"OK dependency_waves: {len(waves)} declared waves == computed")
        for milestone, gate in gates.items():
            tell(f"OK gate {milestone} = {gate}")
        tell(
            f"epics={len(backlog.epics)} features={len(backlog.features)} stories={len(stories)} waves={len(waves)} "
            f"parent_links={parent_links} dependency_edges={dependencies} areas={len(areas)}"
        )
        tell(
            f"research_stories={research} optional_stories={optional} stories_per_milestone="
            + " ".join(f"{m}:{n}" for m, n in per_milestone.items() if n)
        )
        tell("WARNINGS: " + ("none" if not model.warnings(backlog) else "see above"))
        tell("ERRORS: none")
        return EXIT_OK

    backlog = _load_seed(args.backlog, tell_error)
    if backlog is None:
        return EXIT_INVALID
    if client is None:
        client = GhClient(GhRunner(), backlog.repository)
    elif getattr(client, "repository", None) != backlog.repository:
        tell_error(f"INVALID: the client targets {getattr(client, 'repository', None)!r}, the seed names {backlog.repository!r}")
        return EXIT_INVALID
    # apply takes the type mode from the approved plan; plan and verify decide it here
    type_mode = _type_mode(client, args.issue_types, tell) if args.command in ("plan", "verify") else None

    if args.command == "plan":
        try:
            snapshot = client.snapshot()
        except Exception as exc:
            tell_error(f"API FAILURE: cannot read {backlog.repository}: {exc}")
            return EXIT_API_FAILURE
        try:
            id_map = sync.load_map(args.map) if Path(args.map).exists() else None
        except sync.MapError as exc:
            tell_error(f"INVALID: {exc}")
            return EXIT_INVALID
        plan = reconcile.build_plan(backlog, snapshot, id_map=id_map, type_mode=type_mode)
        project_note = None
        if args.project:
            try:
                status = _project_status(client, backlog, snapshot)
            except GhError as exc:
                tell_error(f"API FAILURE: cannot read the Project: {exc}")
                return EXIT_API_FAILURE
            project_note = (
                status["reason"] + " — no Project operations are planned."
                if status["status"] == "disabled"
                else f"Project #{backlog.project_number} holds {status['items']} of {len(backlog.records())} records. "
                "Field mapping needs an approved mapping table before any Project write is planned."
            )
        Path(args.out).write_text(json.dumps(plan.doc(), indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
        Path(args.report).write_text(_report_markdown(plan, backlog, snapshot, type_mode, project_note) + "\n", encoding="utf-8")
        tell(f"plan: {plan.counts}")
        tell(f"ambiguous={len(plan.ambiguous)} review={len(plan.review)} conflicts={len(plan.conflicts)} orphans={len(plan.orphans)}")
        tell(f"plan written to {args.out}; report to {args.report}")
        tell(f"plan sha256: {plan.sha256()}")
        if project_note:
            tell(f"project: {project_note}")
        if plan.has_blocking_findings:
            tell_error("REFUSED: the plan has findings a human must resolve; apply will refuse it")
            return EXIT_REFUSED
        return EXIT_OK

    if args.command == "apply":
        try:
            plan = reconcile.Plan.from_doc(json.loads(Path(args.plan).read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            tell_error(f"INVALID plan: {exc}")
            return EXIT_INVALID
        if plan.issue_type_mode not in reconcile.TYPE_MODES or plan.repository != backlog.repository:
            tell_error("INVALID plan: unknown issue type mode or another repository")
            return EXIT_INVALID
        journal_path = args.journal or str(DEFAULT_STATE_DIR / f"journal-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.jsonl")
        journal = sync.Journal(journal_path, on_event=lambda entry: tell(json.dumps(entry, sort_keys=True, ensure_ascii=False)))
        try:
            result = sync.apply(
                plan, args.approved_plan_sha, backlog, client, only=args.only, journal=journal,
                pacer=pacer or Pacer(), map_path=args.map,
            )
        except sync.Refused as exc:
            tell_error(f"REFUSED: {exc}")
            return EXIT_REFUSED
        except sync.MapError as exc:
            tell_error(f"INVALID: {exc}")
            return EXIT_INVALID
        except sync.ApplyError as exc:
            tell_error(f"API FAILURE (safe to re-run the same command): {exc}")
            return EXIT_API_FAILURE
        tell(f"written: {json.dumps(result.written, sort_keys=True)}")
        tell(f"skipped (already present): {json.dumps(result.skipped, sort_keys=True)}")
        tell(f"map: {result.map_path}; journal: {result.journal_path}")
        return EXIT_OK

    if args.command == "verify":
        if args.plan:
            try:
                plan = reconcile.Plan.from_doc(json.loads(Path(args.plan).read_text(encoding="utf-8")))
            except (OSError, ValueError) as exc:
                tell_error(f"INVALID plan: {exc}")
                return EXIT_INVALID
            if plan.backlog_sha256 != backlog.sha256:
                tell_error(f"INVALID: the plan was built from seed {plan.backlog_sha256}, the seed file is {backlog.sha256}")
                return EXIT_INVALID
        try:
            snapshot = client.snapshot()
            id_map = sync.load_map(args.map) if Path(args.map).exists() else None
        except sync.MapError as exc:
            tell_error(f"INVALID: {exc}")
            return EXIT_INVALID
        except Exception as exc:
            tell_error(f"API FAILURE: cannot read {backlog.repository}: {exc}")
            return EXIT_API_FAILURE
        if args.project:
            try:
                project = _project_status(client, backlog, snapshot)
            except GhError as exc:
                tell_error(f"API FAILURE: cannot read the Project: {exc}")
                return EXIT_API_FAILURE
        else:
            project = None
        report = verify.run(backlog, snapshot, id_map=id_map, project=project, type_mode=type_mode)
        Path(args.out).write_text(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
        tell(f"ok={report['ok']} summary={json.dumps(report['summary'], sort_keys=True)} problems={len(report['problems'])}")
        for problem in report["problems"][:20]:
            tell(f"  {problem['code']} {problem['id'] or '-'}: {problem['detail']}")
        tell(f"project: {json.dumps(report['project'], sort_keys=True)}")
        tell(f"report written to {args.out}")
        return EXIT_OK if report["ok"] else EXIT_MISMATCH

    tell_error(f"unknown command {args.command!r}")
    return EXIT_INVALID


if __name__ == "__main__":
    sys.exit(main())
