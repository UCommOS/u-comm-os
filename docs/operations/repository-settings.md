# Repository settings

The settings `UCommOS/u-comm-os` must have (owner decision D8 of the M0 spec).
They are applied one item at a time through `gh api` in story `S00.02.03`, after
the bootstrap pull request is merged, and each result is recorded below. Until it
is, the "State" column says *pending*.

| Setting | Value | Why | State (2026-12-16) |
|---|---|---|---|
| `allow_merge_commit` | `false` | squash merges only | pending |
| `allow_rebase_merge` | `false` | squash merges only | pending |
| `allow_squash_merge` | `true` | squash merges only | set |
| `squash_merge_commit_message` | `COMMIT_MESSAGES` | keeps every `Signed-off-by` and `Co-Authored-By` of the branch on `main` | set |
| `squash_merge_commit_title` | `PR_TITLE` | the squash commit is named `… (#n)` after its pull request | pending (now `COMMIT_OR_PR_TITLE`) |
| `delete_branch_on_merge` | `true` | branch hygiene | pending |
| `allow_auto_merge` | `false` | M1 story `S02.02.03` enables it once the policy that gates it is proven | set |
| `has_wiki` | `false` | one source of truth for documentation | pending |
| Dependabot alerts | on | public repository, free | pending |
| Dependabot automatic security updates | on | public repository, free | pending |
| Secret scanning | on | risk R5 of the M0 spec | pending |
| Secret scanning push protection | on | risk R5 of the M0 spec | pending |
| Private vulnerability reporting | on | the reporting channel of `SECURITY.md` | pending |
| Actions permissions | enabled, verified creators only | supply-chain floor | pending |

## Ruleset `main-protection`

The definition is [rulesets/main-protection.json](rulesets/main-protection.json):
no deletion, no force-push, changes only through pull requests, the five checks
`policy`, `format-lint`, `test-x86_64`, `test-aarch64` and `license-security`
green on an up-to-date branch, conversations resolved, and **0 required
approving reviews** while the organisation has one member.

It is applied in two steps so that a mistake cannot lock the owner out:

1. created with `enforcement: disabled`, exactly as committed, after the five
   checks have run once on `main`;
2. switched to `active` with one `PUT` that changes only the enforcement.

The M0 spec proposed `evaluate` for the first step. `evaluate` is only available
with GitHub Enterprise (GitHub REST description, 2026-12-16), so `disabled` is the
staging level here. No bypass actor is configured: the owner reaches the ruleset
through the administration API, which a branch ruleset does not restrict.

`required_approving_review_count: 0` is the single-maintainer setting (decision
D3). Raising it, enabling CODEOWNERS review, the merge queue and auto-merge is
story `S02.02.03` and needs a second identity.

## Not changed by an agent

Organisation-level settings are the owner's: `default_repository_permission`,
the two-factor requirement and the commit sign-off requirement. Observed on
2026-12-16: `read`, off, off.
