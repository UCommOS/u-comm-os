# Implementation — Phase 0: approvals and access

| | |
|---|---|
| Goal | Convert the inspection into owner-approved scope and a usable permission model (story **S00.01.01**, risk R2) |
| Depends on | Nothing |
| Estimate | 1 SP · ≤ 0.5 day plus owner turnaround |
| Covers in spec | §3, §4.8, §13 |

## Tasks

- [x] T1 Owner reviews `spec.md` and `inspection-record.md`; answers D1–D10. Answers go into the decision log (`spec.md` §15).
      Done 2026-12-16: all ten answered with the recommended default; `spec.md` §15.
- [ ] T2 Owner grants the missing Project scope personally, in an interactive terminal:
      `gh auth refresh -h github.com -s project` — the agent never changes its own token scopes.
      D5: the owner does this later; the issue part of Phase 2 does not wait for it.
- [ ] T3 Read-only permission re-check; output appended to `inspection-record.md` §5 and §8:
      `gh auth status`, `gh project view 1 --owner UCommOS --format json`,
      `gh project field-list 1 --owner UCommOS --format json --limit 100`,
      `gh project item-list 1 --owner UCommOS --limit 1000 --format json`,
      and a GraphQL read of the Project's views.
      2026-12-16: re-checked before T2 — still `missing required scopes [read:project]`
      (`inspection-record.md` §13.3). Repeats after T2.
- [ ] T4 Discovery: existing fields with their option ids, views, current items, built-in workflows, and
      whether organisation issue types exist (`gh api orgs/UCommOS/issue-types`). Fill the "Project
      mapping" table of Phase 2. Existing fields win; duplicates are never created.
      2026-12-16, partial: issue types are `Task`, `Bug`, `Feature` — no `Epic`/`Story`, so the importer uses
      the `type:*` label fallback (K7) unless the owner creates them. Project discovery waits for T2.
- [x] T5 D3 outcome. With the default (exception) the agent creates the issue drafted below and the owner
      adds an explicit approving comment. With a second maintainer, record the handle instead.
      D3: exception chosen. Issue #119 was created on 2026-12-16 with the drafted text; it states that it is not in force until the owner's explicit approving comment. That comment is still pending.
- [x] T6 Once Phase 2 has created the `S00.01.01` issue: link the inspection record and this spec from
      the issue; the owner's approval comment is the evidence; the story moves to Done as an accepted
      report.
      Evidence comment on #49 (2026-12-16). The owner closes the story after the merge and the post-merge checks.

## Exit criteria

- D1–D10 answered; `gh project view 1 --owner UCommOS` succeeds.
- Project mapping table filled or the blocker recorded (then `S00.02.02` AC5 stays open).
- R2 handling recorded in an issue (or a second maintainer named).

## Draft for the exception issue (D3 default)

**Title:** `Policy exception: R2 independent-review requirement during M0 bootstrap (single maintainer)`

**Body (to be confirmed by the owner before creation):**

> Scope: the six M0 stories `S00.01.01`–`S00.02.04` and their pull requests only. Expires when the M0 gate
> (`S00.02.04`) is accepted or rejected. Reason: `UCommOS` currently has one member; `docs/03-ai-engineering.md`
> requires two independent human approvals for R2 "where available" and blocks R2 otherwise. Compensating
> controls for this window: (1) required checks on both native ISAs; (2) an independent read-only AI review
> posted on every pull request, labelled as AI-generated and advisory; (3) the owner reviews the full diff
> personally; (4) no auto-merge and no merge queue; (5) ruleset and settings are applied only from
> owner-approved committed files; (6) no bot identity approves or merges anything. This exception does not
> lower the risk class of any story and is not a precedent for M1.
