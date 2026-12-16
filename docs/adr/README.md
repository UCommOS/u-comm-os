# Initial ADR register

[Master index](../../MASTER_PLAN.md)

Product decisions are owner-specified; technical implementations remain proposed until tested and reviewed. Create one ADR file per accepted decision (context, alternatives, decision, consequences, evidence, owner/date).

Decisions 0001, 0002, 0003, 0005 and 0007 were accepted on 2026-12-16 because milestone M0 depends on them. The others stay proposed until their story tests them.

| ADR | Decision | Status |
|---|---|---|
| [0001](0001-omarchy-foundation-and-overlay-first.md) | Omarchy as OS foundation; overlay-first vs full fork | Accepted 2026-12-16: Omarchy base and overlay-first |
| [0002](0002-two-initial-host-architectures.md) | x86_64 and aarch64 only as initial hosts | Accepted 2026-12-16 (owner requirement) |
| [0003](0003-rust-first-upstream-first.md) | Rust-first, upstream-first, existing build systems | Accepted 2026-12-16 |
| 0004 | OS ABI and CPU execution backends separated; capability negotiation | Proposed |
| [0005](0005-licensing-dco-and-ai-provenance.md) | Multi-license, DCO and AI provenance | Accepted 2026-12-16; legal review open |
| 0006 | Exact upstream Omarchy version, package snapshots and boot profiles | Proposed; requires tests |
| [0007](0007-protected-pull-requests-and-risk-gates.md) | GitHub protected PR/merge queue, risk gates and human accountability | Accepted 2026-12-16 as policy; merge queue and auto-merge deferred to `S02.02.03` |
| 0008 | AI provider, orchestration and budget; review trust separation | Proposed; trial required |
| 0009 | Sandbox and reference lab trust boundaries | Proposed; threat model required |
| 0010 | Release image formats, update, rollback and signing | Proposed; platform tests |
| 0011 | Android+iOS in M5; iOS research limited by available legal fixtures | Owner requirement; backend proposed |
| 0012 | FEX/Box64/QEMU selection and fallback capability policy | Proposed; experiments required |
