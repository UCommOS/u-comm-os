# Implementation — Phase 2: backlog tool and import

| | |
|---|---|
| Goal | Turn `docs/backlog/backlog.json` into 118 GitHub issues with native hierarchy and dependency links, Project items, and a persisted ID map — idempotently (story **S00.02.02**, risk R2) |
| Depends on | Phase 1 (worktree). Project part additionally needs Phase 0 T2–T4 |
| Estimate | 3 SP · ≤ 1 day of work, plus ≈ 1–3 h of paced background transfer |
| Covers in spec | §4.6, §7, §9, §12.1 |

## Order of work (tests first)

- [ ] T1 Add the test files of `spec.md` §12.1 one module at a time; watch each fail, then implement the module.
- [ ] T2 `model` + `render` + `reconcile` with their tests.
- [ ] T3 `gh` (runner, pagination, retries, pacer) with a fake `gh` executable in the tests — no network in unit tests.
- [ ] T4 `sync` and `verify` against the fake runner; `cli` with the plan-hash gate.
- [ ] T5 Run the whole suite: `cd scripts/github && python3 -m unittest discover -s tests -v` → all green.
- [ ] T6 `validate` on the real seed (must reproduce the inspection result) and `plan --out plan.json --report report.md`.
- [ ] **Checkpoint B.** Owner reviews the tool diff and the dry-run report and records the plan hash.
- [ ] T7 `apply --plan plan.json --approved-plan-sha <hash> --only issues` in the background; monitor the journal.
- [ ] T8 While T7 runs: Phases 3–5. When T7 ends: `verify --out verify-issues.json`; second `apply` → 0 writes.
- [ ] T9 Project part (when readable): `plan --project` → owner approves the mapping table → `apply --only project` → `verify --project`.
      Views: create through the API if supported; otherwise write `docs/backlog/github-project-views.md`
      with exact filter/group/sort specifications for the eleven views.
- [ ] T10 Commit `docs/backlog/issue-map.json`, the tool and tests; attach `verify` output to the `S00.02.02` issue.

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
