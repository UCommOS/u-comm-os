# ADR-0007: Protected pull requests, risk gates and human accountability

| | |
|---|---|
| Status | Accepted as policy. The branch ruleset is applied in story `S00.02.03`. |
| Owner | desmondc9 |
| Date | 2026-12-16 |
| Decided in | M0 spec, decisions D1, D3 and D8 |

## Context

UCommOS intends to let humans and AI agents turn issues into reviewed pull requests
continuously. That only works if "may be merged" is decided by deterministic
mechanisms — required checks and branch rules — and not by the judgement of
whoever or whatever wrote the change. The organisation currently has one member.

## Alternatives

1. **Unprotected `main` with informal review.** Rejected: nothing stops a direct
   push, and an agent could merge its own work.
2. **Classic branch protection with one required approval now.** Rejected for the
   current situation: an author cannot approve their own pull request, so with one
   member every pull request would deadlock.
3. **A ruleset with required checks, zero required approvals while there is one
   maintainer, risk gates and recorded exceptions** (chosen).

## Decision

- **`main` is to be protected by a ruleset.** Its definition is committed at
  `docs/operations/rulesets/main-protection.json` and is applied in story
  `S00.02.03`. The rule:
  no deletion, no force-push, changes only through pull requests, the required
  checks `policy`, `format-lint`, `test-x86_64`, `test-aarch64` and
  `license-security` green on the head commit, the branch up to date, and
  conversations resolved.
- **Approving reviews required: 0 while the organisation has one member.** The
  rule is kept by process: the author never approves their own work, human or AI.
  Raising the count, and requiring CODEOWNERS review, is story `S02.02.03` and
  needs a second identity.
- **Risk classes decide the gate** ([docs/03](../03-ai-engineering.md)):
  R0 and R1 need the checks and one human approval; R2 needs the owners of the
  affected paths and two independent human approvals where available.
- **With one maintainer, R2 needs a recorded exception** ([GOVERNANCE.md](../../GOVERNANCE.md) §4):
  narrow in scope, with compensating controls, time-bound, never granted by a bot.
- **Squash merges only.** Automatic merging and a merge queue stay off until the
  policy that gates them has been demonstrated and tested.
- **Policy changes are themselves R2** and are recorded as ADRs.

## Consequences

- An agent can propose and implement; it never approves or merges on its own
  authority. A human owns every external side effect.
- Every change pays for five checks on two architectures; that is the price of
  "green means green on both ISAs".
- During the single-maintainer period the approval gate is procedural, not
  technical. This is recorded, time-bound and revisited as soon as a second
  maintainer exists.
- A later ADR enables auto-merge and the merge queue with negative tests for
  stale approvals, red checks and risk escalation.

## Evidence

- [docs/03-ai-engineering.md](../03-ai-engineering.md), [docs/04-quality-security.md](../04-quality-security.md),
  [docs/06-repository.md](../06-repository.md), [docs/08-github-project.md](../08-github-project.md)
- [GOVERNANCE.md](../../GOVERNANCE.md), [AI_POLICY.md](../../AI_POLICY.md), [CONTRIBUTING.md](../../CONTRIBUTING.md)
