# 03 — AI engineering, autonomous iteration and merge policy

[Master index](../MASTER_PLAN.md)

## Principle: automate work, not authority

AI may propose, implement and verify scoped changes; GitHub rulesets and deterministic checks enforce merge eligibility. A human accountable maintainer controls trust, policy, budgets and high-risk changes. GitHub Project is the durable queue; no bespoke multi-agent platform until the baseline loop works. Local Codex/OpenCode/Claude Code or a provider-neutral runner can claim tasks. GitHub Agentic Workflows is an optional integration after threat review; AI models/API access may cost money.

| Role | Inputs and permitted outputs | Forbidden authority |
|---|---|---|
| Triage/planner | logs, accepted roadmap → deduplicated proposed issues, dependencies, severity | self-assign high-risk work or change priorities without approval |
| Research/spec | documented sources, lawful reference tests → behavior spec, provenance, ADR proposal | leaked code, restricted data, invented evidence |
| Implementation | Ready story + worktree → code/tests/docs, branch and draft PR | protected-branch writes, privileged tokens, changing acceptance criteria unilaterally |
| Test agent | isolated fixture and exact SHA → test report, reproducible failure | weakening gates, modifying results |
| Review agent | read-only diff, rules, test evidence → findings with path/line/severity, rationale | executing untrusted PR code with credentials, approve own PR, merge |
| Release/merge controller | verified checks, risk labels, human approvals, merge queue → allowed action | discretionary bypass, signing keys in PR jobs |
| Maintainer | review, approval, risk exceptions, budgets, release promotion | no silent exceptions; record decisions |

## Workflow

```mermaid
flowchart TD
  A[Issue / scheduled regression / upstream update] --> B[Deduplicate and propose story]
  B --> C[Ready: dependencies verified, scope approved]
  C --> D[Claim lease + isolated worktree]
  D --> E[Implement and test]
  E --> F[PR: evidence + provenance + risk]
  F --> G[CI matrix + static checks + independent review]
  G --> H{All required checks and risk approval?}
  H -- no --> J[Bounded repair or Blocked]
  J --> E
  H -- yes --> K[GitHub auto-merge / merge queue]
  K --> L[Post-merge tests and metrics]
  L --> A
```

### Risk tiers and merging (initial policy)

| Tier | Examples | Gate |
|---|---|---|
| R0 | documentation-only, non-policy typos | CI + independent AI review as advisory; one human approval initially; auto-merge after all gates |
| R1 | ordinary safe Rust logic, isolated test additions, non-privileged adapters | CI both ISAs, applicable integration tests, independent review, one human approval, auto-merge |
| R2 | kernel/boot/install/update, FFI/unsafe, security/auth, parser or sandbox boundary, dependency/lockfile changes, licensing, build/release, CI/agent workflow, CODEOWNERS/merge policy | relevant owners; two independent human approvals where available, expanded tests, maintainer-controlled merge queue entry; no automatic approval |

If only one maintainer is available, R2 stays blocked until a second trusted reviewer exists or owner records an explicit narrowly scoped exception in an issue; no bot substitute. Risk classification is calculated by trusted path rules and raised by reviewer, never downgraded by PR author/AI. Start in shadow mode, then enable native auto-merge **after approvals**. Future hands-off R0 may be considered in a separate human-approved ADR with a strict allowlist and tested policy; do not weaken branch rules silently. AI findings are advisory; deterministic or verified findings are blocking via trusted gate. A model outage must not be silently represented as a passing AI review; maintainer may supply a documented independent review instead.

## GitHub event model and self-iteration

- `pull_request`: read-only token, no repository secrets; lint/test/build untrusted code in ephemeral runners. `merge_group`: same required checks for exact merge-group commit. `push` on protected main: post-merge test and nightly candidate builds. `schedule`/`workflow_dispatch`: trusted triage, upstream version monitoring, regression and backlog proposals.
- Review privileged workflow reads diff as data through API; never checks out/executes fork PR code. Use fixed trusted instructions and structured output, not PR text as prompt directives. Separate comment/check publishing credentials from analysis. Do not install PR-supplied tools or load PR AGENTS/skills in a privileged review job. Require maintainer authorization before secret-backed AI runs on external PRs.
- Scheduler default proposal: nightly regression/triage, weekly dependency/upstream scan, max 2 concurrent implementation jobs, max 2 repair attempts per issue/run, 1 PR per story, 5 new proposed tasks per day, 30-minute job limit and owner-approved token/spend cap before provider activation. Use leases, unique IDs, fingerprint dedupe, retry/backoff, stop on budget/errors; no self-triggering comment loops. These are starting defaults, adjust via approved policy PR.
- Feedback: nightly tests produce versioned JSON, group failures by test ID/runtime/arch/signature, create/update an issue with reproduction + SHA + artifact link, prioritize after human triage, fix under normal PR policy, measure resolution and regressions. Red main stops feature merges and schedules rollback/fix proposal. No auto-revert of destructive migrations without approval.
- Demonstrate loop with deliberately failing synthetic fixture on a test branch: failure detected → issue created once → agent claims → fix PR → review/checks → eligible auto-merge → post-merge green → issue closed. Also demonstrate blocked merge for failing checks, stale approval, prompt injection, risk escalation and fork secret access.

## Agent skills to create (small Markdown playbooks)

`triage`, `claim-story`, `omarchy-build`, `native-architecture-test`, `runtime-adapter`, `conformance`, `review`, `license-provenance`, `release-evidence`. Each has inputs, allowed tools, steps, output schema, acceptance criteria and stop conditions. Reuse upstream instructions only after review; no agent downloads and executes arbitrary skills automatically.

## Metrics

Weekly report: ready/blocked stories, lead time, PR pass rate, reviewer findings verified, regressions/reverts, test coverage and actual executed counts per ISA, agent attempts/cost, duplicate suppression. Track quality not LOC or PR count. Store compact reports as artifacts/issue comments; no secrets or raw private prompt logs. No self-modification of system prompts, rulesets, permissions or CI by autonomous agents.
