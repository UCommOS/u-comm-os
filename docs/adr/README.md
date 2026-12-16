# Initial ADR register

[Master index](../../MASTER_PLAN.md)

Product decisions are owner-specified; technical implementations remain proposed until tested and reviewed. Create one ADR file per accepted decision (context, alternatives, decision, consequences, evidence, owner/date).

| ADR | Decision | Status |
|---|---|---|
| 0001 | Omarchy as OS foundation; overlay-first vs full fork | Base accepted by owner; overlay proposed |
| 0002 | x86_64 and aarch64 only as initial hosts | Owner requirement |
| 0003 | Rust-first, upstream-first, existing build systems | Proposed engineering policy |
| 0004 | OS ABI and CPU execution backends separated; capability negotiation | Proposed |
| 0005 | Multi-license, DCO and AI provenance | Proposed; legal review |
| 0006 | Exact upstream Omarchy version, package snapshots and boot profiles | Proposed; requires tests |
| 0007 | GitHub protected PR/merge queue, risk gates and human accountability | Proposed; owner approval |
| 0008 | AI provider, orchestration and budget; review trust separation | Proposed; trial required |
| 0009 | Sandbox and reference lab trust boundaries | Proposed; threat model required |
| 0010 | Release image formats, update, rollback and signing | Proposed; platform tests |
| 0011 | Android+iOS in M5; iOS research limited by available legal fixtures | Owner requirement; backend proposed |
| 0012 | FEX/Box64/QEMU selection and fallback capability policy | Proposed; experiments required |
