# Implementation — Phase 6: protection, settings, Project sync and the M0 gate

| | |
|---|---|
| Goal | Make `main` actually protected, prove it with negative tests, finish the Project sync, and hand the owner the M0 gate (stories **S00.02.03** part 2 and **S00.02.04**, risk R2) |
| Depends on | Phase 5 merged (checks exist on `main`); Project part needs Phase 0 T2–T4 |
| Estimate | 3 SP · ≤ 1 day plus paced Project transfer |
| Covers in spec | §4.7, §4.8, K3, K10 |

## Tasks

### Protection

- [x] T1 Commit `docs/operations/rulesets/main-protection.json` (definition below) and
      `docs/operations/repository-settings.md` (the approved list, table form). Land through the evidence
      PR so the definition is reviewed before it is applied.
      Landed with the bootstrap pull request #120 instead of the evidence pull request, so that the documents citing the files are true (listed for owner confirmation in #120; the owner accepted it at Checkpoint C).
- [x] T2 **Owner approval of the exact committed files** (D8 confirmed against the final diff).
      2026-12-16, Checkpoint C: "merging approves these two files"; recorded in the instruction comment on #120.
- [ ] T3 Create the ruleset with `enforcement: evaluate`:
      `gh api --method POST repos/UCommOS/u-comm-os/rulesets --input docs/operations/rulesets/main-protection.json`.
      Observe one PR/push cycle. Then switch to `active` with
      `gh api --method PUT repos/UCommOS/u-comm-os/rulesets/<id> -F enforcement=active`.
- [ ] T4 Negative tests (spec MT-05, MT-06, MT-07). Probes use **empty commits** so that nothing can
      change on `main` even if a rule unexpectedly fails to block. Capture the exact error output, the
      remote SHA before and after, the test PR URL; close and delete the test PR/branch.
- [ ] T5 Apply the settings list one item at a time with `gh api`; snapshot the result with
      `gh api repos/UCommOS/u-comm-os` and store it next to the approved list.

### Project sync (S00.02.02, second half)

- [ ] T6 `plan --project` → mapping table (no duplicate fields; missing select options are listed for
      approval) → owner approves → `apply --only project` (paced) → `verify --project`.
- [ ] T7 Views: create through the API if the Project API supports it; otherwise commit
      `docs/backlog/github-project-views.md` with exact filter/group/sort specifications for the eleven
      views and report them as manual steps.
      The API supports part of it (schema introspection, 2026-12-17, [inspection-record.md](inspection-record.md)
      §17): a view's name, layout, filter and visible fields can be created with `createProjectV2View`
      and changed with `updateProjectV2View`. No mutation sets group-by or sort-by, so those two settings
      are reported as manual steps for each view that needs them.

### Gate (S00.02.04)

- [ ] T8 Evidence PR: this task directory with results filled in, `docs/backlog/issue-map.json`,
      verification reports. Squash-merged by the owner.
- [ ] T9 Post the gate checklist on the `S00.02.04` issue with one link per line; the owner accepts or
      rejects in a human comment.
- [ ] T10 Close stories from real events only; leave anything unverified open and say why.
- [ ] T11 Remove the task worktree after the PR is confirmed merged from the PR's own status.

## Unprotected window (risk R10)

| Event | Time (CST) | Evidence |
|---|---|---|
| Root commit pushed to `main`; the unprotected window starts | 2026-12-16 09:44:25 | `d499cca63260ba3be3bfd1f8b96941733bc20e6b`, `pushed_at 2026-12-16T01:44:29Z` |
| Bootstrap pull request merged; the five checks now exist on `main` | 2026-12-16 14:44:28 | #120, squash commit `0a253725`, post-merge run 49737502115 green |
| Ruleset `main-protection` active; the window ends | _pending (T3)_ | — |

During the window only the single organisation member has write access, and every change to `main` goes
through the owner-approved sequence of this plan.

## Ruleset definition (`docs/operations/rulesets/main-protection.json`)

```json
{
  "name": "main-protection",
  "target": "branch",
  "enforcement": "evaluate",
  "bypass_actors": [],
  "conditions": { "ref_name": { "include": ["~DEFAULT_BRANCH"], "exclude": [] } },
  "rules": [
    { "type": "deletion" },
    { "type": "non_fast_forward" },
    { "type": "pull_request",
      "parameters": { "required_approving_review_count": 0, "dismiss_stale_reviews_on_push": true,
                      "require_code_owner_review": false, "require_last_push_approval": false,
                      "required_review_thread_resolution": true } },
    { "type": "required_status_checks",
      "parameters": { "strict_required_status_checks_policy": true,
                      "checks": [ { "context": "policy" }, { "context": "format-lint" },
                                  { "context": "test-x86_64" }, { "context": "test-aarch64" },
                                  { "context": "license-security" } ] } }
  ]
}
```

`required_approving_review_count: 0` is the single-maintainer setting of D3. Raising it (and enabling
CODEOWNERS review, the merge queue and auto-merge) is story `S02.02.03` and needs a second identity.

## Repository settings (`docs/operations/repository-settings.md`)

| Setting | Value | Why |
|---|---|---|
| `allow_merge_commit`, `allow_rebase_merge` | `false` | squash only (K9) |
| `allow_squash_merge`, `squash_merge_commit_message` | `true`, `COMMIT_MESSAGES` | keeps `Signed-off-by` |
| `squash_merge_commit_title` | `PR_TITLE` | `… (#n)` traceability |
| `delete_branch_on_merge` | `true` | hygiene |
| `allow_auto_merge` | `false` | M1 `S02.02.03` enables it after the policy is proven |
| `has_wiki` | `false` | one source of truth for documentation |
| Dependabot alerts, automatic security fixes | on | public repository, free |
| Secret scanning + push protection | on | R5 |
| Private vulnerability reporting | on | `SECURITY.md` |
| Actions | enabled, verified creators only | supply-chain floor |

Org-level settings are **not** changed by the agent (`default_repository_permission`, 2FA, commit
sign-off); they are listed for the owner in the report.

## Gate checklist for S00.02.04

| # | M0 gate item | Evidence link |
|---|---|---|
| G1 | Reviewed charter and ADRs | PR #1, ADR register |
| G2 | Licensing | `license-security` run, REUSE output |
| G3 | Minimal workspace, native both ISAs | `test-x86_64`, `test-aarch64` runs |
| G4 | Synced GitHub backlog | `verify` report, 118 issues, Project membership |
| G5 | CI and permission model verified | ruleset active, negative tests, settings snapshot |
| G6 | Bootstrap PR not auto-merged | merge event by the owner |
| G7 | Owner approval | comment on `S00.02.04` |

## Verification

```sh
gh api repos/UCommOS/u-comm-os/rulesets --jq '.[] | {id, name, enforcement}'
gh api repos/UCommOS/u-comm-os --jq '{allow_merge_commit, allow_squash_merge, allow_rebase_merge, allow_auto_merge, delete_branch_on_merge, has_wiki, squash_merge_commit_message, security_and_analysis}'
git ls-remote origin refs/heads/main      # unchanged after every negative test
gh pr view <evidence-pr> --json state,mergedAt,mergedBy
git worktree list                          # task worktree gone
```

## Stop conditions

Owner approval of the definition missing; a negative test unexpectedly succeeds (stop, record, do not
"fix" by retrying); Project still unreadable (story `S00.02.02` stays open, gate item G4 is reported as
not met).

## Progress (2026-12-16)

| Item | State |
|---|---|
| T1, T2 | done, see above |
| R2 exception | issue #119 exists; the owner announced the approving comment; until it is there the ruleset and the settings are not applied, because the governance adopted in #120 requires the recorded exception before R2 work starts |
| Project part (T6, T7) | blocked: `gh project view 1 --owner UCommOS` still answers `missing required scopes [read:project]` |
| Evidence | `evidence/import-journal.jsonl` and `evidence/import-verify.json` of this task directory |

### Re-inspection 2026-12-17

Read-only ([inspection-record.md](inspection-record.md) §17); the state is the one recorded above.

| Item | State on 2026-12-17 |
|---|---|
| T3, T4, T5 | not started. No ruleset exists; the repository settings are unchanged. They wait for the owner's approving comment on #119, which still has none |
| T6, T7 | blocked: the token still has no `project` scope. T7 is now known to go through the API for name, layout, filter and visible fields |
| T8–T11 | wait for T3–T7 |

What resumes them, in the order that unblocks the most: the owner's comment on #119 (T3, then T4
and T5), and `gh auth refresh -h github.com -s project` run by the owner (T6 and T7). Neither is
done by the agent: the first is the owner's policy decision and must not be recorded under the
owner's name by a bot (GOVERNANCE.md §4), the second is a permission change (D5).

Housekeeping done on the same day, none of it part of the blocked tasks: the worktree of the bootstrap
pull request is removed because the pull request's own status says `MERGED`; the approved plan and the
dry-run report are preserved outside the repository ([evidence/README.md](evidence/README.md)); the
evidence comment on #49 links to the merge commit instead of the deleted branch
([inspection-record.md](inspection-record.md) §18).

### Change of the staging level

The spec and the rule definition below stage the ruleset with `enforcement: evaluate`. `evaluate` is only
available with GitHub Enterprise (GitHub REST description, `enforcement` of `POST /repos/{owner}/{repo}/rulesets`,
read on 2026-12-16). The organisation is on the Free plan, so the committed file carries `disabled` as the
staging level: created disabled, then switched to `active` with one `PUT` that changes only the enforcement.
