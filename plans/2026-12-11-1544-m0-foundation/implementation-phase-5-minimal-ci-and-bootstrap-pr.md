# Implementation — Phase 5: minimal CI and the bootstrap pull request

| | |
|---|---|
| Goal | Five deterministic checks that run natively on both ISAs, then the reviewed bootstrap PR (story **S00.02.03** part 1, risk R2; carries `S00.01.02`, `S00.02.01`, `S00.02.02`) |
| Depends on | Phases 2 (issues exist for linking), 3, 4 |
| Estimate | 3 SP · ≤ 1 day including CI iterations |
| Covers in spec | §4.5, §4.8, K5, K11 |

## Tasks (tests first)

- [ ] T1 `scripts/ci/dco_check.py` with `scripts/ci/tests/test_dco_check.py` (spec §12.1 `TestDco`).
      Inputs are read from environment variables and validated as 40-hex before use — event payloads are
      data, never shell.
- [ ] T2 `.github/workflows/ci.yml` exactly as spec §4.5: names, runners, permissions, timeouts, no
      secrets, no `pull_request_target`, no path filters.
- [ ] T3 Resolve each third-party action to a full commit SHA; audit source, inputs and license; record
      them in `docs/operations/ci-dependencies.md`. `.github/dependabot.yml` for `cargo` and
      `github-actions` (weekly).
- [ ] T4 Local lint of the workflow files with the same pinned tool versions (actionlint, zizmor
      offline); run the tooling tests.
- [ ] T5 Commit, push the branch, `gh pr create --draft` with the template filled in and
      `Closes #<S00.01.02>`, `Closes #<S00.02.01>`, `Closes #<S00.02.02>`, `Closes #<S00.02.03>`.
- [ ] T6 Watch the run for the exact head SHA on both runners; fix root causes (never relax a check);
      capture run URL and the job log lines showing `uname -m`.
- [ ] T7 Independent review: a separate read-only agent session reviews the diff against the plan and
      the policy files and posts findings (path/line/severity/rationale) as an advisory PR review marked
      as AI-generated. Address or answer every finding in the PR.
- [ ] T8 `gh pr ready`. **Checkpoint C**: owner reviews the full diff, approves and squash-merges (or
      instructs the controller to merge once every gate is green).
- [ ] T9 Post-merge: `push` run on `main` green; record its URL; delete the remote branch (if
      `delete_branch_on_merge` is not yet on); set story statuses from real events.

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
