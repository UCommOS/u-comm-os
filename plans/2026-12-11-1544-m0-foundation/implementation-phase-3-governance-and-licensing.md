# Implementation — Phase 3: governance, licensing and charter documents

| | |
|---|---|
| Goal | Publish the policy set and the decision records that M0 itself relies on (story **S00.01.02**, risk R2) |
| Depends on | Phase 1; D6, D9, D10 answered |
| Estimate | 3 SP · ≤ 1 day |
| Covers in spec | §4.3, K8, K10 |

## Tasks

- [ ] T1 Copy the planning pack into the repository unchanged first (30 files; every sha256 must equal
      `docs/SEED_SHA256SUMS`, which is added in the same commit) — provenance of the seed is then exact.
- [ ] T2 Apply the two reviewed edits to the pack as a separate commit: `MASTER_PLAN.md` checkout path
      (`desmondc9-`) and §5 replaced by the real state with a revision note (1.0 → 1.1).
- [ ] T3 Policy documents (table below). Each states scope, rules, and what it explicitly does **not**
      promise. Text is aligned with `docs/03-ai-engineering.md` and `docs/04-quality-security.md`;
      no new policy is invented — anything beyond the pack is listed in the PR for owner confirmation.
- [ ] T4 Licensing: authoritative texts for `LICENSE-MIT`, `LICENSE-APACHE`, `LICENSES/*.txt`;
      `REUSE.toml` with bulk annotations; per-file SPDX lines where bulk annotation does not apply.
- [ ] T5 ADR files `0001`, `0002`, `0003`, `0005`, `0007` (context, alternatives, decision, consequences,
      evidence, owner/date); update the register rows and links in `docs/adr/README.md`.
- [ ] T6 `.github/CODEOWNERS`, `.github/pull_request_template.md`, `.github/ISSUE_TEMPLATE/*`.
- [ ] T7 Local checks: `reuse lint` (tool installed via `uv tool`, version pinned in
      `docs/operations/ci-dependencies.md`), `cargo deny --locked check` (Phase 4 present), gitleaks on
      the staged tree, link check of all relative Markdown links.
- [ ] T8 Update `README.md` from the root stub to the full public README with the **actual** support matrix.

## File changes

| File | Purpose | Owner of content |
|---|---|---|
| `CONTRIBUTING.md` | Workflow, DCO 1.1, AI-assisted contribution rules, commit and PR format, tests-first | agent drafts, owner approves |
| `GOVERNANCE.md` | Roles, decision rights, single-maintainer rule and exception process, succession | same |
| `SECURITY.md` | Supported versions (none), private reporting, disclosure, key handling | same |
| `AI_POLICY.md` | Role matrix, risk tiers, trust boundary, provenance, no self-modification | derived from `docs/03` |
| `CLEAN_ROOM.md` | Source ledger, lawful fixtures, upstream contribution policies | derived from `AGENTS.md`, `docs/07` |
| `LICENSING.md`, `THIRD_PARTY_NOTICES.md` | License defaults, third-party rules, notice table | derived from `docs/06` |
| `REUSE.toml`, `LICENSES/`, `LICENSE-*` | Machine-checkable licensing | — |
| `docs/adr/000{1,2,3,5,7}-*.md`, `docs/adr/README.md` | Decision records accepted at M0 | owner decision D1 |
| `docs/SEED_SHA256SUMS` | Provenance of the imported planning pack | — |
| `README.md`, `MASTER_PLAN.md` | Public entry points | — |
| `scripts/ci/check_links.py`, `scripts/ci/tests/test_check_links.py` | Relative-Markdown-link check used by this phase and by the `policy` job | — |
| `.github/CODEOWNERS`, `.github/pull_request_template.md`, `.github/ISSUE_TEMPLATE/{bug_report.md,story.md,config.yml}` | Contribution surface | — |

## PR template fields (from `AGENTS.md` step 4)

Linked story IDs and issue numbers (`Closes #n`) · summary · affected components · architecture/targets
tested · risk class as recorded in the backlog · evidence (commands, results, head SHA) · tests run and
tests **not** run · licenses and provenance · AI tool/model usage · human accountable contributor ·
performance-gate statement · documentation checklist.

## Verification

```sh
uvx --from 'reuse==<pinned>' reuse lint          # 0 missing, 0 unused, 0 bad licenses
gitleaks git --staged --redact                   # gitleaks >= 8.19 syntax; verified on the installed 8.30.1
python3 scripts/ci/check_links.py README.md MASTER_PLAN.md docs plans   # 0 broken relative links
```

## Stop conditions

Owner rejects a license default; an authoritative license text cannot be obtained; a policy statement
would contradict the planning pack without an approved ADR.
