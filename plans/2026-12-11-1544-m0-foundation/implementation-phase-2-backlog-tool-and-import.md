# Implementation — Phase 2: backlog tool and import

| | |
|---|---|
| Goal | Turn `docs/backlog/backlog.json` into 118 GitHub issues with native hierarchy and dependency links, Project items, and a persisted ID map — idempotently (story **S00.02.02**, risk R2) |
| Depends on | Phase 1 (worktree). Project part additionally needs Phase 0 T2–T4 |
| Estimate | 3 SP · ≤ 1 day of work, plus ≈ 1–3 h of paced background transfer |
| Covers in spec | §4.6, §7, §9, §12.1 |

## Order of work (tests first)

- [x] T1 Add the test files of `spec.md` §12.1 one module at a time; watch each fail, then implement the module.
      Done 2026-12-16: each module was written test-first; the first run failed with `ModuleNotFoundError`,
      the Rust-free stubs then failed on assertions.
- [x] T2 `model` + `render` + `reconcile` with their tests.
- [x] T3 `gh` (runner, pagination, retries, pacer) with a fake `gh` executable in the tests — no network in unit tests.
      `tests/fakegh.py` is a stand-in for the `gh` binary (modes selected by environment variables, every
      invocation logged) and holds an in-memory GitHub (`FakeClient`) for the sync tests.
- [x] T4 `sync` and `verify` against the fake runner; `cli` with the plan-hash gate.
- [x] T5 Run the whole suite: `cd scripts/github && python3 -m unittest discover -s tests -v` → all green.
      98 tests, 2.7 s, no network (73 before the independent review).
- [x] T6 `validate` on the real seed (must reproduce the inspection result) and `plan --out plan.json --report report.md`.
      `validate`: 34 waves == computed, epics=16 features=32 stories=70, parent_links=102, dependency_edges=117,
      areas=16, research=12, optional=1, stories per milestone M0:6 M1:23 M2:13 M3:9 M4:9 M5:7 M6:3, no warnings,
      no errors — identical to `inspection-record.md` §3. `plan` against the live (empty) repository:
      7 milestones, 26 labels, 118 creates, 0 updates, 102 sub-issue links, 117 blocked-by links,
      0 ambiguous / review / conflicts / orphans.
- [x] **Checkpoint B.** Owner reviews the tool diff and the dry-run report and records the plan hash. Approved 2026-12-16 for plan sha256 `ed4fb77883edbc0474e1423297ba34312346cf5203f16daf0c66f4ccd08de7c1` (0 ambiguous, review, conflicts); issue types: `type:*` labels.
- [x] T7 `apply --plan plan.json --approved-plan-sha <hash> --only issues` in the background; monitor the journal. Run 12:36–13:26 CST: 370 writes (7 milestones, 26 labels, 118 issues, 102 sub-issue links, 117 blocked-by links), 370 journal entries `ok`, 0 unknown, 0 recovered, 0 errors; 49 minutes.
- [x] T8 While T7 ran: Phases 3–5. After T7: `verify` → `ok=true`, 118 issues with marker, 102 parent links and 117 blocked-by links verified through the API, 0 problems; the same approved plan applied again → 0 written, 370 skipped; a new `plan` from live state → 0 operations and 0 findings, which also shows that GitHub returns the bodies as they were written.
- [ ] T9 Project part (when readable): `plan --project` → owner approves the mapping table → `apply --only project` → `verify --project`.
      Views: create through the API if supported; otherwise write `docs/backlog/github-project-views.md`
      with exact filter/group/sort specifications for the eleven views.
- [x] T10 Commit `docs/backlog/issue-map.json` (118 entries, `backlog_sha256` = the seed's), the tool and tests. The `verify` report is quoted in the bootstrap pull request; it is attached to the `S00.02.02` issue (#51) when that issue exists on the merged branch.
- [ ] T11 (after the merge) Attach the verify report to #51; the Project part stays open for T9.

## Decisions taken while implementing (2026-12-16)

| Topic | Decision | Why |
|---|---|---|
| Numbers in bodies | Dependencies, parent epic and feature are linked with real issue numbers; stories are created in the seed's declared wave order, so every blocker exists before a body links to it | spec §4.6 "dependencies with real issue numbers" |
| Children in epic and feature bodies | Listed as `` `ID — Title` `` without links | parents are created before their children; navigation uses native sub-issues; linking children would change every parent body on the next run and break idempotency |
| What the plan hash covers | the whole plan document including the snapshot time; bodies are rendered at apply time from the seed the plan was built from (seed sha256 bound as well) | issue numbers are unknown at plan time |
| Lost answers | creates are sent once; the outcome is resolved from live state (adopt, refuse on duplicates, repeat only when nothing was created) | independent review finding B1: GitHub does not deduplicate titles or markers |
| Precondition of updates | `apply` rebuilds the plan from its own snapshot and refuses when live state changed since the approval | independent review finding B2: a hand edit between plan and apply must never be overwritten |
| Label count | 26, not the 27 estimated in spec §9 | no story carries `risk:R0`; the importer creates only the labels the seed uses |
| Issue types | `type:*` labels | the organisation has only `Task`, `Bug`, `Feature`; creating `Epic`/`Story` is an organisation-level change for the owner |

Total planned writes for the issue part: **370** = 7 + 26 + 118 + 102 + 117 (spec §9 estimated 371).

## Independent review before the import (2026-12-16)

A separate read-only agent session reviewed `scripts/github/` against spec §4.6, §9, §12.1 and the verified
API facts before any write. Findings and their resolution (commit `b51c6b0`):

| Finding | Severity | Resolution |
|---|---|---|
| Creates were retried blindly on a lost answer, which could duplicate an issue or milestone | blocking (M0 import) | creates are sent once; outcome resolved from live state; duplicates refuse the run; links and labels with a lost answer are re-read |
| `apply` executed approved updates without re-checking what the plan relied on | blocking (later re-imports) | `apply` rebuilds the plan from its own snapshot and refuses on any change |
| Oversized bodies/titles failed only inside `apply` | should-fix | checked in `plan`; limit measured with the widest links |
| An all-skipped run did not write the ID map | should-fix | map written after every run, with a real baseline hash |
| No guard against two concurrent `apply` runs | should-fix | lock file next to the journal |
| Server errors were mistaken for "no issue types" / "Project not applicable" | should-fix | only 403/404 and unreadable-Project errors fall back; others are API failures |
| `validate` crashed on some malformed seeds | should-fix | reports errors instead; also checks area-label collisions, malformed gate ids, control text in prose, title length |
| Test gaps (update branches, lost answers, reset header, truncation, issue types) | should-fix | 25 tests added; 98 in total |

Not verifiable offline, to be confirmed by the import itself: whether GitHub returns bodies byte-exact (the
comparisons ignore a trailing newline), and whether milestone titles are deduplicated server-side (the tool
treats duplicate titles as an error either way).

## Module changes

| Module | Responsibility | Key interface |
|---|---|---|
| `scripts/github/ucomm_backlog/model.py` | Load and structurally validate the seed | `load(path) -> Backlog`, `validate(backlog) -> list[str]` |
| `…/render.py` | Titles, bodies, managed-region merge | `issue_title(rec)`, `issue_body(rec, numbers)`, `merge_managed(old, new)` |
| `…/reconcile.py` | Seed vs. GitHub snapshot → plan | `build_plan(backlog, snapshot, project) -> Plan` |
| `…/gh.py` | `gh api` through an argument array; pagination; timeouts; retries; pacing | `GhRunner.run(args)`, `paginate(args)`, `Pacer(budget, window)` |
| `…/sync.py` | Execute a plan serially; journal; ID map | `apply(plan, approved_sha, only)`, `write_map` / `load_map` |
| `…/verify.py` | Post-conditions from live data | `run(plan, project) -> Report` |
| `…/cli.py` | Argument parsing and exit codes | `validate`, `plan`, `apply`, `verify` |
| `scripts/github/tests/test_*.py` | Unit tests per `spec.md` §12.1 | — |

## Interface schema

**CLI**

```text
python3 -m ucomm_backlog validate  [--backlog FILE]
python3 -m ucomm_backlog plan      [--backlog FILE] [--project] --out plan.json --report report.md
python3 -m ucomm_backlog apply     --plan plan.json --approved-plan-sha SHA256 [--only issues|project] [--journal FILE]
python3 -m ucomm_backlog verify    [--plan plan.json] [--project] --out verify.json
```

Exit codes: `0` ok · `1` invalid seed or plan · `2` refused (approval missing or wrong, ambiguous match,
conflict) · `3` API failure after bounded retries — safe to re-run · `4` verification mismatch.

**`plan.json`** (hash = sha256 of the canonical JSON, sorted keys, no whitespace)

| Field | Type | Meaning |
|---|---|---|
| `schema_version` | int | `1` |
| `backlog_sha256` | string | seed the plan was built from |
| `snapshot_at` | string (UTC) | time of the GitHub snapshot |
| `counts` | object | creates, updates, labels, milestones, sub-issue links, blocked-by links, Project adds, field edits |
| `ambiguous`, `conflicts` | arrays | never written automatically; presence → exit 2 |
| `operations` | array | ordered `{op, id, args}` records |

**`docs/backlog/issue-map.json`**

| Field | Type | Meaning |
|---|---|---|
| `schema_version` | int | `1` |
| `repository`, `project_number` | string, int | `UCommOS/u-comm-os`, `1` |
| `backlog_sha256` | string | provenance of the map |
| `generated_at` | string (UTC) | last successful write |
| `items` | object `ID → record` | `issue_number`, `issue_id`, `url`, `project_item_id` (nullable) |

**Issue text contract:** title `[ID] Title`; first body line `<!-- ucomm-id: ID -->`; generated content
between `<!-- ucomm:managed-start -->` and `<!-- ucomm:managed-end -->`; human text outside the markers is
never touched.

**Project mapping** (fill in Phase 0 T4; existing fields win)

| Seed field | Project field | Type | Options |
|---|---|---|---|
| status | Status | single select | Backlog, Ready, In Progress, In Review, Verification, Blocked, Done |
| type | Type | single select or issue type | Epic, Feature, Story |
| priority | Priority | single select | P0, P1, P2 |
| milestone | Milestone | single select | M0 … M6 |
| area | Area | single select or text | 16 areas |
| risk | Risk | single select | R0, R1, R2 |
| dependencies | native blocked-by links | — | body list as fallback |
| — | Host ISA, Guest ISA | — | left empty at import; set per story |

## Budget (from `spec.md` §9)

371 writes for the issue part, ≤ 826 for the Project part; 8 s between writes; ≤ 450 writes per rolling
hour; 60 s timeout per call; ≤ 5 attempts.

## Verification

```sh
cd scripts/github && python3 -m unittest discover -s tests -v
python3 -m ucomm_backlog validate
python3 -m ucomm_backlog plan --out plan.json --report report.md
python3 -m ucomm_backlog apply  --plan plan.json --approved-plan-sha "$APPROVED" --only issues
python3 -m ucomm_backlog apply  --plan plan.json --approved-plan-sha "$APPROVED" --only issues   # second run: 0 writes
python3 -m ucomm_backlog verify --out verify-issues.json
gh issue list --repo UCommOS/u-comm-os --state all --limit 200 --json number --jq length           # 118
```

## Stop conditions

Dry-run not approved; ambiguous or conflicting matches appear; API errors persist after retries; the
Project cannot be read (issue part may still complete; the story stays open).
