# Implementation — Phase 3: governance, licensing and charter documents

| | |
|---|---|
| Goal | Publish the policy set and the decision records that M0 itself relies on (story **S00.01.02**, risk R2) |
| Depends on | Phase 1; D6, D9, D10 answered |
| Estimate | 3 SP · ≤ 1 day |
| Covers in spec | §4.3, K8, K10 |

## Tasks

- [x] T1 Copy the planning pack into the repository unchanged first (30 files; every sha256 must equal
      `docs/SEED_SHA256SUMS`, which is added in the same commit) — provenance of the seed is then exact.
- [x] T2 Apply the two reviewed edits to the pack as a separate commit: `MASTER_PLAN.md` checkout path
      (`desmondc9-`) and §5 replaced by the real state with a revision note (1.0 → 1.1).
- [x] T3 Policy documents (table below). Each states scope, rules, and what it explicitly does **not**
      promise. Text is aligned with `docs/03-ai-engineering.md` and `docs/04-quality-security.md`;
      no new policy is invented — anything beyond the pack is listed in the PR for owner confirmation.
- [x] T4 Licensing: authoritative texts for `LICENSE-MIT`, `LICENSE-APACHE`, `LICENSES/*.txt`;
      `REUSE.toml` with bulk annotations; per-file SPDX lines where bulk annotation does not apply.
- [x] T5 ADR files `0001`, `0002`, `0003`, `0005`, `0007` (context, alternatives, decision, consequences,
      evidence, owner/date); update the register rows and links in `docs/adr/README.md`.
- [x] T6 `.github/CODEOWNERS`, `.github/pull_request_template.md`, `.github/ISSUE_TEMPLATE/*`.
- [x] T7 Local checks: `reuse lint` (tool installed via `uv tool`, version pinned in
      `docs/operations/ci-dependencies.md`), `cargo deny --locked check` (Phase 4 present), gitleaks on
      the staged tree, link check of all relative Markdown links.
- [x] T8 Update `README.md` from the root stub to the full public README with the **actual** support matrix.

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
| `.github/CODEOWNERS`, `.github/pull_request_template.md`, `.github/ISSUE_TEMPLATE/{bug_report.yml,story.yml,config.yml}` | Contribution surface | — |

## PR template fields (from `AGENTS.md` step 4)

Linked story IDs and issue numbers (`Closes #n`) · summary · affected components · architecture/targets
tested · risk class as recorded in the backlog · evidence (commands, results, head SHA) · tests run and
tests **not** run · licenses and provenance · AI tool/model usage · human accountable contributor ·
performance-gate statement · documentation checklist.

## Verification

```sh
reuse lint                                       # REUSE 6.3.0: 0 missing, 0 unused, 0 bad licenses
gitleaks git --staged --redact                   # gitleaks >= 8.19 syntax; verified on the installed 8.30.1
python3 scripts/ci/check_links.py .              # every Markdown file: 0 broken relative links
```

## Stop conditions

Owner rejects a license default; an authoritative license text cannot be obtained; a policy statement
would contradict the planning pack without an approved ADR.

## Progress (2026-12-16)

| Task | Evidence |
|---|---|
| T1 | commit `3a8abcb`: 30 files, every sha256 equal to the 2026-12-11 list, `sha256sum -c docs/SEED_SHA256SUMS` passes |
| T2 | commit `7855d19`: checkout path and section 5, revision 1.0 → 1.1 with a history line |
| T3, T4, T5, T6, T8 | commit `4239e0f` |
| T7 | `reuse lint`: 0 missing, 0 unused, 0 bad, every tracked file covered, "compliant with version 3.3 of the REUSE Specification"; `gitleaks git --staged`: no leaks; `check_links.py .`: 0 broken relative links in every Markdown file. The verification command above first named only four roots, which left the seven policy pages unchecked; the second independent review caught it and the command now checks the whole repository |

### Beyond the planning pack — listed for owner confirmation

The policy documents restate the pack. The following statements are not in it and
are confirmed (or changed) by the owner in the bootstrap pull request:

1. `LICENSING.md`: the dependency allow-list for Rust crates (MIT, Apache-2.0 with
   or without LLVM exception, BSD-2-Clause, BSD-3-Clause, ISC, Zlib, Unicode-3.0,
   CC0-1.0) and "sources: crates.io only". The pack gives the licence defaults only.
2. `LICENSING.md`, `REUSE.toml`: trivial repository configuration and `Cargo.lock`
   are placed under CC0-1.0.
3. `GOVERNANCE.md` §6: succession is "not arranged yet", with three steps the owner
   will take before the first external maintainer joins. The pack only asks for a
   succession and escalation path.
4. `SECURITY.md`: "supported versions: none, the default branch on a best-effort
   basis", the described handling of a report (triage, private fix, advisory, credit)
   and the good-faith research statement.
5. `CLEAN_ROOM.md` §6: the procedure for a suspected contamination.
6. `CONTRIBUTING.md`: branch names (`feature/<story-id>-<topic>`, `fix/<topic>`),
   Conventional Commits subjects of at most 72 characters, and the pull request
   title as the commit subject of the squash.
7. `.github/pull_request_template.md` asks for a "Performance and scalability"
   statement; the UCommOS pack does not require one.
8. `.github/ISSUE_TEMPLATE/*`: a bug report form and a "proposed story" form (YAML issue
   forms), with blank issues disabled.
9. `docs/backlog/README.md` said that the entries are "planned, not created GitHub
   issues". A third reviewed edit of the pack replaces that sentence now that the
   import is verified.
10. `LICENSING.md` and ADR-0005: contributions are inbound under the same terms as
    outbound, and there is no contributor licence agreement. The pack decides the
    outbound licences only.
11. `LICENSING.md`: the name "UCommOS", logos and artwork are not covered by the
    licences. The pack only asks to verify trademarks and artwork separately.
12. `CONTRIBUTING.md`: how a Dependabot pull request passes the DCO check — a
    maintainer signs the update off under their own identity before merging; the
    check makes no exception for automated authors.
13. `GOVERNANCE.md` §4, `AI_POLICY.md` §5, ADR-0007: with one member the owner, who
    is the author of record of agent-assisted work, may merge after the checks are
    green and the independent review is answered; an agent merges only on that
    explicit instruction. The pack's merge-controller role implies this; the
    documents state it.
14. `docs/operations/rulesets/main-protection.json` and
    `docs/operations/repository-settings.md` are part of this pull request rather
    than of a later one, so that the documents that cite them tell the truth. The
    ruleset file carries `enforcement: disabled` as its staging level, because
    `evaluate` is only available with GitHub Enterprise (GitHub REST description),
    where the spec proposed `evaluate`.
15. Details of `SECURITY.md` (what a report should contain, that a leaked credential
    is revoked) and of `CLEAN_ROOM.md` (which sources are allowed, how upstream
    contribution policies are respected).

### Third-party texts in `LICENSES/`

| File | Source | sha256 |
|---|---|---|
| `Apache-2.0.txt` (and root `LICENSE-APACHE`) | apache.org, byte-identical to fsfe/reuse-tool | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` |
| `MIT.txt` | SPDX License List `text/MIT.txt` | `b05785f9f18e6716bab63424b11454513b9943a222595b70411009202fc592b5` |
| `CC-BY-4.0.txt` | creativecommons.org `legalcode.txt` | `9ba9550ad48438d0836ddab3da480b3b69ffa0aac7b7878b5a0039e7ab429411` |
| `CC0-1.0.txt` | creativecommons.org, byte-identical to the SPDX and fsfe texts | `a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499` |
