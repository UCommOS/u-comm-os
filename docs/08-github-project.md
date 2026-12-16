# 08 — GitHub Projects and agile operations

[Master index](../MASTER_PLAN.md) · [Backlog](backlog/README.md)

Project: `https://github.com/orgs/UCommOS/projects/1/views/1`. Repository: `UCommOS/u-comm-os`. Use native Issues/sub-issues when available: Epic → Feature → User Story. Each has stable ID in title and body marker. Use issue types if configured; fallback labels `type:epic`, `type:feature`, `type:story`. No duplicate creation; never close or overwrite existing human issues blindly.

## Fields and views

Status: Backlog, Ready, In Progress, In Review, Verification, Blocked, Done. Type, Priority P0/P1/P2, Milestone M0–M6, Area, Host ISA, Guest ISA, Risk R0/R1/R2, Owner/Assignee; use native dependency links where available or exact IDs in body. Views: Master Backlog (hierarchy), Roadmap by milestone, M1 Platform, M1 AI Engineering, Ready by dependencies, Cross-ISA, Windows, macOS, Mobile, Blocked and Release gates. Use existing project fields instead of conflicting duplicates. If native project view API is not supported, document manual view creation rather than invent API.

## Import contract

1. Verify `gh auth status`, `gh repo view UCommOS/u-comm-os`, `gh project view 1 --owner UCommOS`. If insufficient scopes, owner uses interactive `gh auth refresh -s project` as appropriate; repo issue/write privileges and org app restrictions separately verified. Never print tokens. Earlier connector writes returned 403; local authorization is not guaranteed.
2. Validate JSON schema, stable IDs, all parent/dependency refs, acyclic graph; produce dry-run report including intended creates/updates/links. Fetch all existing issues (paginated) and project items, map by stable marker `<!-- ucomm-id: S01.01.01 -->` and/or exact prefix. Report ambiguous matches. Require maintainer review for conflicting updates and initial mass import.
3. Create Epics, Features then Stories; parent IDs resolved from real returned issue numbers; add dependencies/sub-issues using supported GitHub API or task lists and links fallback. Each issue includes objective, scope, acceptance, tests, dependencies, risk, milestone, source plan link, Definition of Done. Use `gh issue create --repo ... --title ... --body-file ...` with properly escaped arguments, never raw shell interpolation. Add issue using `gh project item-add 1 --owner UCommOS --url <actual-issue-url>`; set fields with documented `gh project item-edit`/API after discovering IDs. Use native repo milestones if suitable.
4. Persist ID→issue mapping (no credentials) under `docs/backlog/issue-map.json` or trusted sync state. Re-run safely after partial failure; do not recreate already existing issues. Rate-limit and handle API errors. Update only managed fields; preserve human comments/edits. Verify counts, every parent relationship, and project membership from API. Report permission failures and manual steps.
5. Readiness: only mark a story Ready when dependencies are Done with evidence, acceptance/risk clear, owner and required lab/resources available. For M0 initial bootstrap, project import itself may be tracked in local ledger until Issues access is fixed. No false Done statuses. GitHub is live execution ledger; seed changes are reviewed through PR.

## Definition of Done

PR linked, acceptance criteria verified on relevant architecture/runtime, actual tests recorded, review and risk approvals complete, provenance and docs updated, merged under rules, post-merge verification passed (or accepted research report). Parent feature/epic Done only when its required children are complete; optional experiments explicitly distinguished. Blockers stay visible. Record new regressions and defects as new linked issues, not silent edits to results.
