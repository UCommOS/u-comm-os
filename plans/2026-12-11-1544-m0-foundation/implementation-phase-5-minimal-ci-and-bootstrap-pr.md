# Implementation — Phase 5: minimal CI and the bootstrap pull request

| | |
|---|---|
| Goal | Five deterministic checks that run natively on both ISAs, then the reviewed bootstrap PR (story **S00.02.03** part 1, risk R2; carries `S00.01.02`, `S00.02.01`, `S00.02.02`) |
| Depends on | Phases 2 (issues exist for linking), 3, 4 |
| Estimate | 3 SP · ≤ 1 day including CI iterations |
| Covers in spec | §4.5, §4.8, K5, K11 |

## Tasks (tests first)

- [x] T1 `scripts/ci/dco_check.py` with `scripts/ci/tests/test_dco_check.py` (spec §12.1 `TestDco`).
      Inputs are read from environment variables and validated as 40-hex before use — event payloads are
      data, never shell.
- [x] T2 `.github/workflows/ci.yml` exactly as spec §4.5: names, runners, permissions, timeouts, no
      secrets, no `pull_request_target`, no path filters.
- [x] T3 Resolve each third-party action to a full commit SHA; audit source, inputs and license; record
      them in `docs/operations/ci-dependencies.md`. `.github/dependabot.yml` for `cargo` and
      `github-actions` (weekly).
- [x] T4 Local lint of the workflow files with the same pinned tool versions (actionlint, zizmor
      offline); run the tooling tests.
- [x] T5 Commit, push the branch, `gh pr create --draft` with the template filled in and
      `Closes #<S00.01.02>`, `Closes #<S00.02.01>`, `Closes #<S00.02.02>`, `Closes #<S00.02.03>`.
      Draft pull request #120, opened 2026-12-16 with `Refs #50`, `Refs #52`, `Refs #51`, `Refs #53` (see the deviation below).
- [x] T6 Watch the run for the exact head SHA on both runners; fix root causes (never relax a check);
      capture run URL and the job log lines showing `uname -m`.
      Run 49728198168 on `34814bd8f896`: five checks `success`. `test-x86_64`: `uname -m` → `x86_64`, `rustc 1.100.1`, 10 tests, `ucomm 0.0.0 (x86_64-unknown-linux-gnu)`. `test-aarch64` on `ubuntu-24.04-arm`: `uname -m` → `aarch64`, rustup installed the pinned toolchain, `rustc 1.100.1`, 10 tests, `ucomm 0.0.0 (aarch64-unknown-linux-gnu)`. `policy`: 14 commits DCO-checked, 0 broken links, 121 tooling tests, zizmor and actionlint clean. `license-security`: REUSE 100/100, cargo-deny 0.22.3.
- [x] T7 Independent review: a separate read-only agent session reviews the diff against the plan and
      the policy files and posts findings (path/line/severity/rationale) as an advisory PR review marked
      as AI-generated. Address or answer every finding in the PR.
      Two sessions: the importer (before the import) and the rest of the pull request. Findings and resolutions are posted on #120 as an advisory review labelled AI-generated; every finding is addressed in `b51c6b0`, `a5c4ba1`, `890bd91` and `4961b54`.
- [x] T8 `gh pr ready`. **Checkpoint C**: owner reviews the full diff, approves and squash-merges (or
      instructs the controller to merge once every gate is green).
      2026-12-16: the owner reviewed head `20c842b99aef` and instructed the agent to squash-merge; the instruction is recorded on #120. Merged at 14:44:28 CST as `0a2537256c4f084fd48bc32d489fec38c9ab97ff` (`feat: M0 foundation — charter, Rust workspace, backlog importer, CI (#120)`); the squash message carries the branch's `Signed-off-by` and `Co-Authored-By` trailers. The same instruction approved applying the committed ruleset and repository-settings files in Phase 6.
- [x] T9 Post-merge: `push` run on `main` green; record its URL; delete the remote branch (if
      `delete_branch_on_merge` is not yet on); set story statuses from real events.
      Run 49737502115 on `0a253725`: five checks `success` (https://github.com/UCommOS/u-comm-os/actions/runs/49737502115). Remote branch `feature/m0-foundation` deleted. Evidence comments posted on #50, #51, #52 and #53; closing a story is the owner's decision.

## File changes

| File | Content |
|---|---|
| `.github/workflows/ci.yml` | Jobs `policy`, `format-lint`, `test-x86_64`, `test-aarch64`, `license-security` |
| `.github/dependabot.yml` | `cargo` (`/`, weekly), `github-actions` (`/`, weekly) |
| `scripts/ci/dco_check.py`, `scripts/ci/tests/` | DCO verification of PR commits |
| `scripts/ci/check_links.py` | Relative-Markdown-link check (added in Phase 3) |
| `docs/operations/ci-dependencies.md` | Inventory: name, version, SHA, source, license, why |

## Workflow skeleton

```yaml
name: CI
on:
  pull_request:
  push:
    branches: [main]
  workflow_dispatch:
permissions: {}
concurrency:
  group: ci-${{ github.ref }}          # merge_group handling is added with the merge queue (M1)
  cancel-in-progress: true
jobs:
  policy:            { runs-on: ubuntu-24.04,      timeout-minutes: 20, permissions: { contents: read } }
  format-lint:       { runs-on: ubuntu-24.04,      timeout-minutes: 20, permissions: { contents: read } }
  test-x86_64:       { runs-on: ubuntu-24.04,      timeout-minutes: 20, permissions: { contents: read } }
  test-aarch64:      { runs-on: ubuntu-24.04-arm,  timeout-minutes: 20, permissions: { contents: read } }
  license-security:  { runs-on: ubuntu-24.04,      timeout-minutes: 20, permissions: { contents: read } }
```

## Verification

```sh
gh run list --repo UCommOS/u-comm-os --branch feature/m0-foundation --json databaseId,headSha,status,conclusion
gh run view <id> --repo UCommOS/u-comm-os --json jobs --jq '.jobs[] | [.name, .conclusion] | @tsv'
gh pr checks <n> --repo UCommOS/u-comm-os
```

Expected: five checks, all `success`, on the head SHA; the `test-aarch64` job log shows `aarch64`.

## Stop conditions

A required check cannot be made green without weakening it; an action cannot be pinned or audited; the
independent review finds a blocking policy violation; the owner withholds approval.

## Progress (2026-12-16)

| Task | Evidence |
|---|---|
| T1 | commit `1e0490f`: `scripts/ci/dco_check.py`, 12 tests; on this branch's own commits the check passes |
| T2 | commit `1e0490f`: `.github/workflows/ci.yml` as spec §4.5 |
| T3 | commit `1e0490f`: `docs/operations/ci-dependencies.md` — see the deviation below; `.github/dependabot.yml` cargo and github-actions, weekly, 7-day cooldown |
| T4 | locally with the pinned versions: `actionlint` 1.7.12 clean, `zizmor --offline` 1.33.1 "No findings to report" (both had findings on the first draft: a YAML error and a missing Dependabot cooldown); 121 tooling tests pass (98 importer, 23 CI scripts) |

### Deviation from spec §4.5, for owner confirmation

The spec names five third-party actions to pin by commit SHA (checkout, REUSE,
cargo-deny, actionlint, zizmor). The audit of the actions found that
`fsfe/reuse-action` builds on the floating image tag `fsfe/reuse:6`, and that
`cargo-deny-action` ships cargo-deny 0.22.2 and downloads it without a checksum
check. The workflow therefore keeps **`actions/checkout` v7.0.1 as the only
third-party action** and installs REUSE 6.3.0, zizmor 1.33.1, actionlint 1.7.12
and cargo-deny 0.22.3 in the jobs at exact versions, with binaries checked
against sha256. This follows K5 ("fewer third-party actions to audit") more
strictly than the spec's wording.

### Deviation in the pull request links, for owner confirmation

The spec's T5 lists `Closes #…` for four stories. `AGENTS.md` step 6 and
`docs/08` make a story Done only after the post-merge checks pass, and two of the
four (`S00.02.02`, `S00.02.03`) are not complete at merge time. The pull request
therefore links all four with `Refs` and the owner closes each story with evidence.
