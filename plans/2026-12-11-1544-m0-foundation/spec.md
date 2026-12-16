# M0 Foundation — spec

| | |
|---|---|
| Task | `plans/2026-12-11-1544-m0-foundation` |
| Milestone / epics | **M0 only** — E00 Foundation & governance (F00.01, F00.02) |
| Stories | S00.01.01 · S00.01.02 · S00.02.01 · S00.02.02 · S00.02.03 · S00.02.04 |
| Risk | R2 (five stories) / R1 (`S00.02.01`) — per `docs/backlog/backlog.json` |
| Repository / project | `UCommOS/u-comm-os` (public; root commit on `main` since 2026-12-16) · UCommOS Project #1 |
| Upstream plan | `MASTER_PLAN.md`, `docs/01`–`09`, `docs/adr/README.md`, `docs/backlog/*` |
| Status | **Checkpoint A approved and Phase 1 done on 2026-12-16.** Decision log: §15. Evidence: [inspection-record.md](inspection-record.md) (§13–§14 for 2026-12-16) |

## 1. Background and goals

`MASTER_PLAN.md` defines M0 as an acceptance gate, not a date: *reviewed charter/ADRs, licensing, minimal
workspace, synced GitHub backlog, CI and permission model verified*, with the bootstrap PR **not**
auto-merged. M1 must not start before the gate is accepted.

This task turns the planning pack into a reviewable repository foundation and a live GitHub backlog,
and it proves — with evidence — that the permission and protection model actually works. Goals:

1. Make `UCommOS/u-comm-os` a protected, squash-only repository whose content arrived through an
   owner-approved first commit plus reviewed pull requests.
2. Publish the charter: governance, security, AI-policy, clean-room and licensing documents, plus the
   decision records that M0 itself relies on.
3. Provide a minimal, pinned Rust workspace and a minimal five-check CI that runs natively on x86_64 and
   aarch64.
4. Import the canonical backlog (16 epics, 32 features, 70 stories) into GitHub Issues and Project #1
   idempotently, with a re-runnable tool and a persisted ID → issue map.
5. Hand the owner a gate checklist so that M0 can be accepted or rejected on evidence.

## 2. Scope

**In**

| Story | Deliverable |
|---|---|
| S00.01.01 | This inspection record + spec; owner approval of scope and of the ADR register |
| S00.01.02 | Governance/licensing policy set, REUSE configuration, CODEOWNERS, ADR files 0001/0002/0003/0005/0007 |
| S00.02.01 | Pinned toolchain, virtual Cargo workspace, one dependency-free `ucomm` CLI crate with tests, `Cargo.lock` |
| S00.02.02 | Backlog validator/importer with unit tests; 118 issues with hierarchy and dependency links; Project items and fields; `docs/backlog/issue-map.json` |
| S00.02.03 | Minimal CI (`policy`, `format-lint`, `test-x86_64`, `test-aarch64`, `license-security`), PR/issue templates, Dependabot; ruleset on `main` staged after the checks exist; negative tests; repository settings |
| S00.02.04 | Gate evidence pack and owner acceptance |

**Out (deferred to their own stories — "do not implement future layers before prerequisites")**

- Everything in M1+: Omarchy baseline, images, boot tests (`S01.*`), agent pipeline, claim/lease, review
  gate, merge queue, auto-merge (`S02.*`), evidence schema, CodeQL, `integration`/`review-gate`/`required-gate`
  aggregator, fork trust-boundary proofs (`S03.*`), release (`S04.*`), and all M2–M6 compatibility work.
- The directories of `docs/06-repository.md` that belong to M1+ (`platform/`, `agents/`, `runtimes/`,
  `execution/`, `graphics/`, `desktop/`, `third-party/`, `conformance/`). No empty stubs.
- CI-driven Project synchronisation and a GitHub App: M0 uses the maintainer's local `gh` authentication.
- Enabling "required approvals" or CODEOWNERS-required review: impossible with one member (§4.8).

## 3. Current-state analysis

Full detail is in [inspection-record.md](inspection-record.md). The findings that shape the design:

| # | Finding | Design consequence |
|---|---|---|
| F1 | The local checkout directory is empty and **not** a git repository; `git` inside it resolves to an ancestor repository | Initialise deliberately in Phase 1; never run repository-wide git commands there before that |
| F2 | The GitHub repository is **empty**: no branch, so no pull-request base | Owner-approved root commit on `main` first; everything else through PRs (K1) |
| F3 | A pull request must link a work item, but no issue exists yet | Build the import tool first, import, then open the PR (K2) |
| F4 | A ruleset must reference check names that already exist | Create the ruleset only after the checks have run on `main` (K3) |
| F5 | One organisation member; five M0 stories are R2 | Owner-recorded narrowly scoped exception, or a second maintainer (D3) |
| F6 | An author cannot approve their own PR | Required approvals stay at 0 until a second identity exists (K3) |
| F7 | Token lacks `project` scope; Project #1 unreadable | Owner refreshes the scope; Project step is "discover, then map" |
| F8 | Seed backlog validates cleanly: 118 nodes, 102 parent links, 117 dependency edges, acyclic, waves consistent, 0 existing issues | Dry-run = 118 creates, 0 updates, 0 ambiguous |
| F9 | Toolchain on the workstation is x86_64-only; ARM64 evidence only from hosted runners | `test-aarch64` runs on `ubuntu-24.04-arm` (label verified) |

Update 2026-12-16 (re-inspection, [inspection-record.md](inspection-record.md) §13): F1 no longer applies —
the checkout had been initialised as a git repository (unborn `main`) before Phase 1 ran. F2 was true until
the approved root commit of Phase 1. F7 and A9 were confirmed again. New facts that the design consumes:
the organisation's issue types are `Task`, `Bug`, `Feature` only (no `Epic`/`Story`), so §4.6 uses the
`type:*` label fallback unless the owner creates those types; `gh api --include` returns the rate-limit
headers on success and on error; one GraphQL query returns every issue with its labels, milestone, parent
and `blockedBy` links, which the tool uses for its snapshot and for `verify`.

## 4. Solution design

### 4.1 Bootstrap sequence

```text
CHECKPOINT A — owner: scope, D1–D10, token scope, R2 exception
  │
Phase 1  root commit on main (owner-approved, plain push) ── worktree feature/m0-foundation
  │
Phase 2  backlog tool (tests first) → validate → plan (dry-run report)
CHECKPOINT B — owner: approve tool + dry-run (plan hash)
  │        apply (paced, journaled, resumable) → 118 issues → issue-map.json
  │        ┆ runs in the background while…
Phase 3  governance, licensing, ADRs, planning pack, README       (S00.01.02)
Phase 4  Rust workspace skeleton                                    (S00.02.01)
Phase 5  minimal CI → push → PR #1 → checks on both ISAs → independent AI review
CHECKPOINT C — owner: review full diff, approve, squash-merge
  │
Phase 6  ruleset (evaluate → active) + repository settings (owner-approved JSON)
         negative tests → evidence           (S00.02.03)
         Project items/fields/views           (S00.02.02, needs project scope)
CHECKPOINT D — owner: M0 gate (S00.02.04); only then M1 planning
```

Why this order: F2 → the root commit precedes everything; F3 → the tool and import precede the PR so the
PR can link real issue numbers; F4 → the ruleset is last. Phases 3–5 never touch the files Phase 2 owns,
so one agent can run the paced import in the background while writing the rest.

### 4.2 Repository layout at the end of M0

```text
u-comm-os/
  AGENTS.md  MASTER_PLAN.md  README.md
  CONTRIBUTING.md  GOVERNANCE.md  SECURITY.md  AI_POLICY.md  CLEAN_ROOM.md
  LICENSING.md  THIRD_PARTY_NOTICES.md  REUSE.toml
  LICENSE-MIT  LICENSE-APACHE  LICENSES/{MIT,Apache-2.0,CC-BY-4.0,CC0-1.0}.txt
  Cargo.toml  Cargo.lock  rust-toolchain.toml  deny.toml
  crates/ucomm-cli/{Cargo.toml,src/main.rs,src/lib.rs,tests/cli.rs}
  docs/{01-…-09-*.md, SEED_SHA256SUMS, adr/, backlog/, operations/}
  scripts/ci/{dco_check.py,check_links.py,tests/}   scripts/github/{ucomm_backlog/,tests/}
  plans/2026-12-11-1544-m0-foundation/
  .github/{workflows/ci.yml, dependabot.yml, CODEOWNERS, pull_request_template.md, ISSUE_TEMPLATE/}
  .gitignore  .gitattributes  .editorconfig
```

### 4.3 Governance, licensing and decision records

| File | Content (minimum) |
|---|---|
| `README.md` | Public mission, **actual** status ("pre-alpha; no images; nothing is supported yet"), honest empty support matrix, links |
| `CONTRIBUTING.md` | Issue → story → branch → PR flow, DCO 1.1 sign-off, AI-assisted contributions, commit format, tests-first |
| `GOVERNANCE.md` | Roles and decision rights (owner, maintainer, reviewer, contributor), single-maintainer rule and the exception process, succession |
| `SECURITY.md` | Supported versions (none yet), private reporting, no public disclosure, signing keys never in PR jobs |
| `AI_POLICY.md` | Role matrix and risk tiers from `docs/03-ai-engineering.md`, trust boundary, provenance, "no self-modification of policy/CI/merge logic" |
| `CLEAN_ROOM.md` | Source ledger, lawful fixtures, prohibition of leaked/decompiled code, Wine/Darling upstream policies |
| `LICENSING.md`, `THIRD_PARTY_NOTICES.md`, `REUSE.toml`, `LICENSES/` | `MIT OR Apache-2.0` for original code, CC-BY-4.0 for documentation, DCO; notice table (empty at M0); REUSE 3 annotations for bulk-covered files; authoritative license texts |
| `.github/CODEOWNERS` | `@desmondc9` (verified handle) for `.github/`, `docs/operations/`, `scripts/`, licenses and policy documents; informative until a second owner exists |
| `docs/adr/000{1,2,3,5,7}-*.md` | Context, alternatives, decision, consequences, evidence, owner/date — only the ADRs M0 depends on; the register keeps the rest as "Proposed" |
| `MASTER_PLAN.md` | Fix the checkout path (`desmondc9-`), replace §5 with the real state, keep revision history |

ADR positions proposed for M0: 0001 Omarchy foundation + overlay-first (owner accepts overlay-first now),
0002 two host ISAs (already owner requirement), 0003 Rust-first / upstream-first (governs the workspace),
0005 licensing + DCO + AI provenance (legal review still recorded as open), 0007 protected PR flow and
risk gates (merge queue and auto-merge explicitly deferred to `S02.02.03`).

### 4.4 Starter Rust workspace

- `rust-toolchain.toml` pins one exact stable channel; the version is chosen at execution as the newest
  stable that `rustup` installs on both `x86_64-unknown-linux-gnu` and `aarch64-unknown-linux-gnu`
  (candidate: 1.99.1, the version already installed and verified on the workstation).
- Virtual workspace, `resolver = "3"`, edition 2024, `[workspace.lints.rust] unsafe_code = "deny"`
  (safe Rust by default; a future crate that needs `unsafe` must open an ADR).
- One crate, `crates/ucomm-cli` (binary `ucomm`), **no third-party dependencies**: `--version` prints
  `ucomm <version> (<target triple>)`; `--help`; unknown arguments exit 2. Unit tests for the version
  line and target triple, one integration test that runs the built binary.
- `deny.toml` encodes the license allow-list from `LICENSING.md`; `Cargo.lock` is committed and every
  CI command runs with `--locked`.

### 4.5 Minimal CI (`.github/workflows/ci.yml`)

Events `pull_request`, `push` to `main`, `workflow_dispatch`. Top-level `permissions: {}`, each job
`contents: read`; no secrets; no `pull_request_target`; no caches; `timeout-minutes: 20`; no path filters
in M0 (all checks run for every change, so no required check can be left pending).

| Check (exact name) | Runner | Steps |
|---|---|---|
| `policy` | `ubuntu-24.04` | repository-tooling unit tests (`python3 -m unittest`) · DCO sign-off on every PR commit (`scripts/ci/dco_check.py`) · actionlint · zizmor offline |
| `format-lint` | `ubuntu-24.04` | `cargo fmt --all -- --check` · `cargo clippy --locked --all-targets -- -D warnings` |
| `test-x86_64` | `ubuntu-24.04` | `cargo test --locked --all-targets`; asserts `uname -m == x86_64` |
| `test-aarch64` | `ubuntu-24.04-arm` | `cargo test --locked --all-targets`; asserts `uname -m == aarch64` |
| `license-security` | `ubuntu-24.04` | `reuse lint` · `cargo deny --locked check` |

Toolchain: the runner's pre-installed `rustup` reads `rust-toolchain.toml` (no toolchain action). The
remaining third-party actions (checkout, REUSE, cargo-deny, actionlint, zizmor) are pinned to full commit
SHAs, recorded with name/version/SHA/source/license in `docs/operations/ci-dependencies.md`, and
audited before first use. `integration`, `review-gate` and the `required-gate` aggregator are **not**
created in M0; they belong to `S02.02.02`/`S03.01.02`.

### 4.6 Backlog import and GitHub model

Tool `scripts/github/ucomm_backlog/` (Python ≥ 3.10, standard library only, calls `gh` through an
argument array — never a shell string). Subcommands: `validate` (schema, IDs, references, acyclic,
waves), `plan` (reconcile seed against a snapshot of GitHub → intended creates / updates / links /
ambiguous matches / conflicts), `apply` (serial, paced, journaled; **refuses to run without the hash of
the plan the maintainer approved**), `verify` (counts, every parent link, every dependency, Project
membership and fields). Second run must create nothing.

| Concept | GitHub object | API |
|---|---|---|
| Epic / Feature / Story | Issue titled `[ID] Title`, first body line `<!-- ucomm-id: ID -->` | `POST /repos/…/issues` |
| Epic → Feature → Story | Native sub-issues | `POST …/issues/{n}/sub_issues` (`issue id`) |
| Story dependencies | Native "blocked by" links; IDs also listed in the body as fallback | `POST …/issues/{n}/dependencies/blocked_by` |
| Milestone | Repository milestones `M0`…`M6` | `POST /repos/…/milestones` |
| Type | Issue type **if the organisation already has it configured**; otherwise `type:epic/feature/story` labels | — |
| Risk, priority, area, research, gate | Labels `risk:R0…R2`, `priority:P0…P2`, `area:<slug>` (16), `research`, `gate` | `POST /repos/…/labels` |
| Status / Type / Priority / Milestone / Area / Host ISA / Guest ISA / Risk | **Existing** Project fields, discovered after scope is granted; mapping recorded in the dry-run | GraphQL |

Issue bodies carry objective, scope, out of scope, acceptance, testing, DoD, dependencies with real issue
numbers, risk, milestone and the source plan link, inside a marked generated region
(`<!-- ucomm:managed-start -->` … `<!-- ucomm:managed-end -->`). Text outside that region belongs to
humans and is never overwritten. Conflicting updates are reported, never applied automatically.

Idempotency key: the stable ID marker (primary) and the exact `[ID]` title prefix (secondary). Two
issues with one marker → error, nothing is written. ID → issue number, issue id, URL and Project item id
are persisted in `docs/backlog/issue-map.json` after every successful write.

### 4.7 Branch protection and repository settings

Ruleset `main-protection` (definition committed at `docs/operations/rulesets/main-protection.json`,
applied by `gh api` only after the owner approves that exact file):

- `deletion` and `non_fast_forward` — block delete and force-push.
- `pull_request` — PR required; approving reviews **0** while the organisation has one member;
  stale reviews dismissed; conversation resolution required; CODEOWNERS review and last-push approval off.
- `required_status_checks` — `policy`, `format-lint`, `test-x86_64`, `test-aarch64`, `license-security`,
  branch must be up to date.
- No bypass actors. Enforcement `evaluate` first, then `active` once the PR flow is proven.

Repository settings (owner-approved list, applied in Phase 6, snapshot stored in
`docs/operations/repository-settings.md`): squash merge only (`COMMIT_MESSAGES` so `Signed-off-by`
survives), delete branch on merge, auto-merge off, wiki off, Dependabot alerts + security updates on,
secret scanning + push protection on, private vulnerability reporting on, Actions limited to verified
creators.

### 4.8 Review and merge during M0

| Step | Who | Rule |
|---|---|---|
| Author | Agent, committing under the owner's identity with `Signed-off-by` and an AI `Co-Authored-By` trailer | Owner is the accountable human contributor |
| Independent review | A **separate** agent session, read-only (diff + rules), findings with path/line/severity posted as an advisory PR review, labelled as AI-generated | Author never reviews its own diff; AI findings are advisory |
| Approval + merge | Owner | Reviews the full diff, approves, squash-merges (or explicitly instructs the controller to merge after all gates are green) |
| R2 coverage | Owner-recorded exception issue (D3) or a second maintainer | No bot substitute, no second bot identity |

## 5. Key decisions and rationale

| # | Decision | Rationale | Rejected alternative |
|---|---|---|---|
| K1 | Minimal owner-approved root commit + one reviewed bootstrap PR | An empty repository has no PR base; `MASTER_PLAN.md` §3 | Pushing the whole bootstrap directly |
| K2 | Import issues before opening the PR; the tool ships in the same PR | PRs must link work items; GitHub is the live ledger. Bootstrap exception, stated explicitly: the tool is authored under the stable ID `S00.02.02` from the owner-supplied backlog before its own GitHub issue exists, because that issue is created by this tool; the PR links the issue as soon as it exists | Local ledger only |
| K3 | Ruleset last; 0 required approvals during the single-maintainer period | F4, F5, F6 | Required approvals = 1 now (deadlock) |
| K4 | Dependency-free starter CLI with only `--version`/`--help` | Minimal supply chain; no speculative modules | Adding clap/serde at M0 |
| K5 | Pre-installed `rustup` + `rust-toolchain.toml`; SHA-pinned, inventoried actions | Fewer third-party actions to audit | Toolchain action |
| K6 | Importer: Python stdlib + `gh`, serial, paced, journaled, plan-hash gated | GitHub secondary limits; reviewable; no new runtime deps | Rust tool with HTTP crates; manual creation |
| K7 | Native milestones, sub-issues and blocked-by links; labels only where no native feature exists | `docs/08-github-project.md` | Custom tracking fields by guess |
| K8 | Discover Project fields, then map | F7 — "use existing project fields instead of conflicting duplicates" | Assuming default fields |
| K9 | Squash-only, `COMMIT_MESSAGES` | DCO survives squash | Merge commits |
| K10 | Ruleset and settings are versioned files applied after approval | Audit trail without an organisation audit log | Click-ops without a record |
| K11 | Tooling tests live in `policy` | Keeps the published check-name contract unchanged | A new check name |

## 6. Page/screen ↔ requirement mapping

Not applicable: M0 delivers no user interface. The only human-facing surfaces are GitHub Issue bodies and
Project views; their mapping to requirements is §7 and §4.6.

## 7. Data flow (three layers) and reuse classification

| Layer | Data | Reuse decision |
|---|---|---|
| Presentation | Issue title/body/labels/milestone, sub-issue tree, blocked-by badges, Project table columns (Status, Type, Priority, Milestone, Area, Host ISA, Guest ISA, Risk) | **Reuse** GitHub native Issue and Project UI |
| Domain | `backlog.json` records → reconciliation against a GitHub snapshot → plan (create/update/link/conflict) → ID map | **New**: `ucomm_backlog` (no existing tool imports Epic/Feature/Story seeds with sub-issues, blocked-by links and Project fields) |
| Storage | GitHub Issues (title, body, labels, milestone, type), sub-issue and dependency links, Project items and field values, `docs/backlog/issue-map.json` | **Reuse** GitHub as the ledger; **new**: one JSON map file |

Field traceability: every seed field (`id`, `title`, `objective`, `scope`, `out_of_scope`, `acceptance`,
`testing`, `definition_of_done`, `dependencies`, `risk`, `priority`, `milestone`, `area`, `required`,
`research`, `parent`) appears either in the issue body, in a label/milestone, in a Project field, or in a
native link; the `verify` step checks each one.

## 8. Event storming

Write chains:

| Actor | Command | Event | Follow-up |
|---|---|---|---|
| Maintainer | `apply --approved-plan-sha` | Issues #1…#118 created, links set, map written | PR body gets `Closes #n` links; Project items added; `verify` report attached to `S00.02.02` |
| Maintainer | merges PR #1 (squash) | `main` carries CI workflows and checks | Ruleset evaluate → active; post-merge `push` CI run |
| Agent | pushes branch / opens PR | Check runs on exact head SHA | Reviewer session posts findings; owner reviews |
| Owner | changes seed in a PR | `backlog.json` changes | Re-run `plan`/`apply` updates only the generated region and links |
| Owner | records exception / approves gate | Policy fact | Story status transitions by a human from real events only |

Read views (queries): Master Backlog (group by parent item), Roadmap by milestone (group by Milestone),
Ready by dependencies (Status = Ready, no open blocker), M1 Platform / M1 AI Engineering (Area filters),
Cross-ISA / Windows / macOS / Mobile (Area filters), Blocked (Status = Blocked), Release gates (label `gate`).
Sorting is by Priority then ID; no pagination beyond GitHub's own.

## 9. Performance and capacity

Baseline taken 2026-12-11 from GitHub Docs and the live repository state; there is no database, cache,
queue or user traffic in M0.

| Item | Number | Source |
|---|---|---|
| CI runners (public repository, free) | x64 `ubuntu-24.04` and arm64 `ubuntu-24.04-arm`, 4 vCPU / 16 GB / 14 GB each; five jobs ≈ 20–40 runner-minutes per run | GitHub Docs, hosted runners |
| Primary API limit | 5,000 requests/hour per user, shared across tokens | GitHub Docs, REST rate limits |
| Secondary limits | ≤100 concurrent; ≤900 points/min REST; ≤2,000 points/min GraphQL; **≤80 content-generating requests/min and ≤500/hour**; GET 1 pt, GraphQL mutation 5 pt, REST write 5 pt | GitHub Docs, REST rate limits |
| Estimated writes, issue part | 371 = 7 milestones + 27 labels + 118 issues + 102 sub-issue links + 117 blocked-by links | Seed counts (§3 of the record) |
| Estimated writes, Project part | ≤ 826 = 118 item adds + ≤ 6 field edits × 118 | §4.6 |
| Estimated reads | snapshot ≈ 10 GET; verify ≈ 400 GET | — |

Decisions derived from the limits: concurrency 1; write pacing 8 s (≈ 450/h, 90 % of the hourly budget);
a local sliding-window budget stops writes before the hour's limit is reached; wall-clock ≈ 1 h for the
issue part and ≈ 2 h more for the Project part, resumable; every `gh` call has a 60 s hard timeout, at most
5 attempts, backoff honouring `retry-after` / `x-ratelimit-reset` and otherwise 60 s × 2ⁿ capped at 15 min;
CI jobs 20 min. Failure visibility: non-zero exit, JSON-lines journal, `verify` report.

Performance gate (verify-stage checklist): triggered by "external system calls" (GitHub API) only — no
SQL, list endpoints, database batch writes, caches or scheduled jobs. Answers: calls are serial and
bounded; timeouts and bounded retries at the only layer; no structure that slows as data grows (all
lookups are in-memory over ≤ 118 records). Accepted performance debt: none. Follow-up: none.

## 10. Risks and mitigations

| # | Risk | L | Mitigation |
|---|---|---|---|
| R1 | `project` scope cannot be granted | M | Import the issue part; Project step waits; `S00.02.02` stays open and visibly blocked — never marked Done |
| R2 | R2 stories without a second reviewer | H | D3: owner-recorded exception with named compensating controls, or a second maintainer |
| R3 | Secondary rate limit during import | M | Pacing, budget, journal, resume; a second `apply` continues where the journal stopped |
| R4 | `ubuntu-24.04-arm` label or behaviour differs | L | First CI run proves it; a cross-compiled job would be labelled "not native" and would not satisfy `S00.02.03` |
| R5 | Secrets or private data published in a public repository | H | Plans written for publication; gitleaks before every commit and push; secret scanning + push protection on after Phase 6 |
| R6 | Squash merge drops DCO sign-off | M | `COMMIT_MESSAGES` squash message; `policy` check on PR commits |
| R7 | Ruleset misconfiguration blocks the owner | L | `evaluate` before `active`; settings versioned; owner is repository admin |
| R8 | Planning-pack facts drift (runner labels, tool versions, Omarchy release) | M | Each is re-verified at the story that consumes it; record dates |
| R9 | AI authorship and provenance unclear | M | Trailer on every commit, AI/provenance section in the PR template, ADR-0005 |
| R10 | Interim window in which `main` is unprotected (root commit → ruleset) | L | Only one member has write access; window measured in hours; recorded in `S00.02.03` |

## 11. Acceptance criteria

Each criterion is verified by a command or a live check; none is satisfied by a mock result.

| Story | Criteria |
|---|---|
| S00.01.01 | AC1 `inspection-record.md` committed; AC2 owner approval of scope and ADR register recorded as a human comment on the `S00.01.01` issue; AC3 no destructive edit (ancestor repository untouched: `git status` unchanged) |
| S00.01.02 | AC1 the nine policy/licensing files and `REUSE.toml` exist; AC2 `reuse lint` → 0 missing/unused/bad licenses in `license-security`; AC3 `cargo deny check` passes with the allow-list from `LICENSING.md`; AC4 ADR files 0001/0002/0003/0005/0007 carry owner/date; AC5 CODEOWNERS names only verified handles |
| S00.02.01 | AC1 `rust-toolchain.toml` pins an exact channel; AC2 `cargo fmt --check`, `clippy -D warnings`, `cargo test --locked` pass locally; AC3 the same pass in CI natively on x86_64 and aarch64 for the exact head SHA; AC4 `Cargo.lock` committed, no third-party dependency; AC5 every crate has source and tests (no empty module) |
| S00.02.02 | AC1 `validate` passes; AC2 dry-run approved, plan hash recorded; AC3 118 issues, each marker unique; AC4 102 sub-issue links and 117 blocked-by links verified through the API; AC5 every issue is a Project item with mapped fields (or the story stays open); AC6 a second `apply` creates 0 issues and 0 links; AC7 `issue-map.json` committed and equal to the live state |
| S00.02.03 | AC1 the five checks are green on the exact head SHA of PR #1 on both native runners (run URLs); AC2 ruleset exists, `evaluate` then `active`, with the committed definition; AC3 a direct push to `main` is rejected; AC4 a force-push to `main` is rejected; AC5 a PR with a failing check cannot be merged; AC6 owner approval recorded |
| S00.02.04 | AC1 evidence pack links every AC above; AC2 owner accepts or rejects the gate in a human comment; AC3 no M1 story has left `Backlog` before acceptance |

## 12. Test plan

### 12.1 Unit tests (methods)

`scripts/github/tests/` — `unittest`, standard library only, run in the `policy` job.

| Test class → method | Method under test | Scenarios |
|---|---|---|
| `TestModel.test_load_valid` | `model.load` | valid seed; empty seed |
| `TestModel.test_load_malformed` | `model.load` | invalid JSON; missing key; wrong element type |
| `TestModel.test_duplicate_id` | `model.validate` | duplicate ID; malformed ID; parent prefix mismatch |
| `TestModel.test_unresolved_reference` | `model.validate` | unknown parent; unknown dependency; self-dependency |
| `TestModel.test_cycle` | `model.validate` | dependency cycle detected, members named |
| `TestModel.test_waves_and_gates` | `model.validate` | declared waves ≠ computed; gate → unknown story |
| `TestRender.test_title` / `test_body` | `render.issue_title`, `render.issue_body` | epic/feature/story; marker first line; all seed fields present; body under 60,000 chars; title under 256 chars |
| `TestRender.test_merge_managed` | `render.merge_managed` | human text outside region preserved; region replaced; missing end marker → error |
| `TestReconcile.test_empty_snapshot` | `reconcile.build_plan` | 118 creates, 0 updates |
| `TestReconcile.test_existing_match` | `reconcile.build_plan` | matched by marker → no create; matched by title only → flagged for review |
| `TestReconcile.test_ambiguous` | `reconcile.build_plan` | two issues with one marker → error, plan refuses |
| `TestReconcile.test_conflict` | `reconcile.build_plan` | human-edited managed region → conflict reported, not scheduled |
| `TestGh.test_argument_array` | `gh.GhRunner.run` | arguments passed as a list (no shell); 40-hex input validated before use |
| `TestGh.test_timeout_and_retries` | `gh.GhRunner.run` | timeout raises; 403/429 with `retry-after` → sleep then retry; exhausted attempts → error |
| `TestGh.test_pagination` | `gh.GhRunner.paginate` | several pages collected; page cap respected |
| `TestPacer.test_budget` | `gh.Pacer` | window never exceeds budget; sleep computed; blocked until a slot frees |
| `TestSync.test_order_and_resume` | `sync.apply` (fake runner) | epics → features → stories; parents resolved from returned numbers; partial failure → resume creates only what is missing |
| `TestSync.test_idempotent` | `sync.apply` | second run → 0 creates, 0 links, 0 field edits |
| `TestSync.test_plan_hash_gate` | `sync.apply` / `cli.main` | missing or wrong approved hash → refuses, no API call |
| `TestSync.test_map_roundtrip` | `sync.write_map` / `load_map` | round trip; corrupted file → error |
| `TestVerify.test_all` | `verify.run` | missing issue, wrong parent, missing dependency, count mismatch → fail; clean → pass; Project disabled → `not-applicable` with reason |
| `TestDco.test_all` | `dco_check.evaluate` | signed-off OK; missing sign-off; sign-off ≠ author; merge commit skipped; trailer from another author |
| `TestLinks.test_all` | `check_links.check` | relative link resolves; broken link reported with file and target; external URLs and anchors ignored; fenced code skipped |

### 12.2 Manual test cases (use cases)

| ID | Preconditions | Steps | Expected result | Traces |
|---|---|---|---|---|
| MT-01 | Tool built, tests green | run `validate`, `plan` | report shows 118 creates / 0 updates / 0 ambiguous; plan hash printed | S00.02.02 AC1–2 |
| MT-02 | MT-01 approved | `apply --approved-plan-sha` | journal completes; spot-check 5 issues (1 epic, 1 feature, 3 stories): marker, labels, milestone, links | S00.02.02 AC3–4 |
| MT-03 | MT-02 | `apply` again, then `verify` | 0 creates, 0 links; verify exit 0 | S00.02.02 AC6–7 |
| MT-04 | Branch pushed | open PR #1 | five checks on head SHA; `uname` lines show both architectures | S00.02.01 AC3, S00.02.03 AC1 |
| MT-05 | PR #1 merged, ruleset active | `git commit --allow-empty` on `main`, `git push` | push rejected by ruleset; remote `main` unchanged | S00.02.03 AC3 |
| MT-06 | MT-05 | `git push --force` with an amended **empty** commit | rejected; remote `main` unchanged | S00.02.03 AC4 |
| MT-07 | CI on `main` | open a test PR containing a failing test | merge control blocked by the failing check; PR closed and branch deleted afterwards | S00.02.03 AC5 |
| MT-08 | Project readable | read Project items/fields | 118 items; fields as mapped; missing views created (API) or documented (manual) | S00.02.02 AC5 |
| MT-09 | PR #1 open | owner reads governance and ADR files | approval or change requests recorded | S00.01.02 AC4 |
| MT-10 | Settings applied | `gh api repos/UCommOS/u-comm-os` | snapshot equals the approved list | S00.02.03 AC6 |

### 12.3 Test data — creation and cleanup

No shared Dev/UAT environment exists. Test data is: the test branch and PR of MT-07 (labelled `test`,
closed and deleted after evidence is captured), the empty probe commits of MT-05/06 (never land; local
branch deleted afterwards), and the task worktree (removed after merge). The import's own data is the
desired production backlog, not test data. Unit tests use a synthetic in-memory seed and a fake runner.

### 12.4 Impact on existing tests

None: the repository is empty and has no tests.

### 12.5 Tests not run in this step

No unit test exists yet (no code written). Replaced so far by the one-off offline validator in §3 of the
inspection record. CI has not run: there is no commit.

## 13. Approvals and owner decisions

| Checkpoint | Needs | Blocks |
|---|---|---|
| **A — now** | D1–D10 below; token scope refreshed | Phases 1–6 |
| B | Tool diff + dry-run plan hash | `apply` |
| C | Full review of PR #1, approval, squash-merge | Phase 6 |
| D | Gate acceptance | M1 |

| # | Decision | Recommended default |
|---|---|---|
| D1 | M0 scope = this spec; ADR 0001 (incl. overlay-first), 0002, 0003, 0005, 0007 accepted at M0 | Approve |
| D2 | First commit: root commit (`README.md`, `LICENSE-MIT`, `LICENSE-APACHE`, `.gitignore`, `.gitattributes`) pushed directly to `main` by the agent under the owner's identity with DCO sign-off | Approve |
| D3 | R2 with one maintainer | Owner records a narrowly scoped exception for the M0 stories (agent drafts the issue); alternative: name a second maintainer |
| D4 | Backlog import: 118 creates, GitHub model of §4.6; Project part approved separately once readable | Approve |
| D5 | Token scope | Owner runs `gh auth refresh -h github.com -s project` personally |
| D6 | Licensing: `MIT OR Apache-2.0` (original code), CC-BY-4.0 (documentation incl. the planning pack), DCO 1.1, REUSE | Approve |
| D7 | Commit identity and AI trailer | Keep the owner as author; `Co-Authored-By: GLM-5.4 via OpenCode <noreply@z.ai>`; keep or switch the public e-mail (GitHub noreply address) |
| D8 | Repository settings of §4.7 and the ruleset definition | Approve the list now; apply the committed JSON in Phase 6 |
| D9 | Names: worktree identifier `ucommos`; checkout `~/Repos/desmondc9-u-comm-os`; fix the `MASTER_PLAN.md` path | Approve |
| D10 | Commit `plans/` (this task directory) to the public repository | Approve — files are written to be publishable |

## 14. References

- Planning pack: `MASTER_PLAN.md`, `AGENTS.md`, `docs/01-architecture.md` … `docs/09-sources.md`,
  `docs/adr/README.md`, `docs/backlog/README.md`, `docs/backlog/backlog.json` (sha256 `ff7cfa38…afebc`).
- GitHub Docs (2026-12-11): about-rulesets; managing-a-merge-queue; github-hosted-runners;
  about-code-scanning-with-codeql; rate-limits-for-the-rest-api; REST sub-issues; REST issue-dependencies.
- [inspection-record.md](inspection-record.md) — commands and outputs behind every claim above.

## 15. Decision log (filled in at checkpoint A)

The owner answered all ten decisions on 2026-12-16 (about 09:40 CST) in the OpenCode session that executes
this task, choosing the recommended default each time. "Session answer" below means the answer was given
interactively to that session; for D2 the answer is additionally proven by the push it authorised.

| # | Decision | Owner's answer | Date / evidence |
|---|---|---|---|
| D1 | M0 scope and ADRs accepted at M0 | Approved as recommended | 2026-12-16, session answer |
| D2 | Root commit on `main` | Approved: the agent commits and pushes the five files | 2026-12-16 09:44 CST — `d499cca63260ba3be3bfd1f8b96941733bc20e6b`, verified through the API ([inspection-record.md](inspection-record.md) §14) |
| D3 | R2 with one maintainer | Owner-recorded M0 exception; the agent drafts the issue after the backlog import and the owner adds an explicit approving comment | 2026-12-16, session answer |
| D4 | Backlog import | Model approved; Checkpoint B (dry-run report and plan hash) is still required before any write | 2026-12-16, session answer |
| D5 | Project token scope | Owner grants it later; the issue part runs first; the Project part is re-checked before it runs and otherwise stays open | 2026-12-16, session answer |
| D6 | Licensing defaults | Approved; `LICENSE-MIT` carries `Copyright (c) 2026 UCommOS contributors` | 2026-12-16, session answer |
| D7 | Commit identity and AI trailer | Keep the owner's existing git identity (the same one used in the owner's other public repositories); trailer `Co-Authored-By: GLM-5.4 via OpenCode <noreply@z.ai>` | 2026-12-16, session answer |
| D8 | Ruleset and repository settings | Approved in principle; the committed definition needs approval before Phase 6 applies it | 2026-12-16, session answer |
| D9 | Names and path fix | Approved; the worktree follows the naming rule's creation timestamp, so it is `2026-12-16-0944-ucommos-m0-foundation` | 2026-12-16, session answer |
| D10 | `plans/` committed to the public repository | Approved | 2026-12-16, session answer |

Open item carried from Phase 0 T4 for Checkpoint B: the organisation has no `Epic`/`Story` issue types.
Creating them is an organisation-level change the owner would make personally; until then the importer uses
`type:epic` / `type:feature` / `type:story` labels (K7).
