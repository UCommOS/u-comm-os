# 05 — Roadmap, dependencies and parallel execution

[Master index](../MASTER_PLAN.md) · [Backlog](backlog/README.md)

No calendar promises. Milestones are acceptance gates, not dates. M0 and M1 are the only initial delivery scope.

| Milestone | Gate (all required stories) | Parallel workstreams |
|---|---|---|
| M0 Foundation | reviewed charter/ADRs, licensing, minimal workspace, synced GitHub backlog, CI and permission model verified | foundation, project import, CI setup; bootstrap PR not auto-merged |
| M1 Dual-ISA OS + AI engineering | both x86_64 and ARM64 images boot/install/reach desktop on reference profiles; updates/recovery; native CI; end-to-end AI repair/review/merge demo and negative tests; release evidence | A: x86 image/boot; B: ARM image/boot; C: agent pipeline/review; D: quality/security and docs |
| M2 Universal runtime core | safe ELF/PE/Mach-O inspect, capability-based planning, native Linux and both cross-ISA Linux routes validated; isolation/benchmark evidence | planner, FEX/Box64, QEMU, sandbox and conformance |
| M3 Windows compatibility | pinned Wine adapters, same-ISA and cross-ISA fixtures with statuses; Proton and graphics tests; unsupported paths honestly recorded | Windows same ISA, cross-ISA, graphics, test lab |
| M4 macOS compatibility | Darling same-ISA validated where feasible, GUI/CLI evidence; explicit cross-ISA experiment reports; unified app integration | Darling x86, ARM, DBT research, desktop portals |
| M5 Mobile compatibility | **Android and iOS start together**, independent deliverables: Android container proof and iOS HLE feasibility/proof or documented blocked result; shared mobile input lifecycle interface | Android/Waydroid, iOS/touchHLE+Darling research, shared mobile UX |
| M6 Expansion | OpenHarmony investigation, HAP feasibility, ongoing compatibility improvements | Harmony and regression maintenance |

Research stories may conclude infeasible with accepted evidence. This completes research, not a runtime capability. A blocked required product gate cannot be declared delivered; owner may revise scope via ADR/plan PR with accurate release label.

```mermaid
flowchart LR
  M0 --> A[M1 x86 platform]
  M0 --> B[M1 ARM platform]
  M0 --> C[M1 AI loop]
  M0 --> D[M1 quality and release]
  A --> G{M1 combined gate}
  B --> G
  C --> G
  D --> G
  G --> M2
  M2 --> W[M3 Windows]
  M2 --> X[M4 Darling research]
  W --> M4
  X --> M4
  M4 --> AN[M5 Android]
  M4 --> IO[M5 iOS]
  AN --> MG[M5 shared gate]
  IO --> MG
  MG --> M6
```

## Execution waves

1. **Bootstrap**: owner checks repository/permissions and approves charter; establish governance and starter workspace, issue sync, CI check names. No risky code or release. Sequential bootstrap of rulesets after first commits/checks.
2. **Parallel foundation**: platform baseline lock then native x86 and ARM validation run independently. AI policy → review gate → loop rehearsal; quality/security controls run in parallel, integrated before any real auto-merge. Limit concurrent agents by budget and overlapping files.
3. **Release join**: both target images and AI negative tests must pass; combine docs, SBOM, recovery, release proof. Release only after owner approval.
4. **Compatibility**: stable runtime contract first; Linux cross-ISA routes then Windows runtime integration. macOS research may start once M2 interfaces stabilize, but does not hold back Windows work. Android+iOS enter M5 together. No expansion while M1 objectives are incomplete except explicitly approved research.

## Parallelism rules

One story/branch/worktree per agent; separate ownership by paths and runtime versions. Shared contracts and lock files have a single owner per wave; dependent agents consume reviewed schemas, not unmerged changes. Use leases (claim owner, timestamp, expiry), explicit dependency checks, at most 2 active coding agents initially; increase only with CI and review capacity. CI test matrices parallelize by architecture, runtime and fixture; serialize image/release jobs per profile and protected signing. Do not assign two agents the same story or overlapping edits without coordination. Rebase through queue, never overwrite other work. Backlog status is live truth; use dependency DAG in JSON to compute Ready candidates and report blockers.

Recommended first sprint: all M0 stories only; next sprint start M1 platform and AI lanes concurrently. No dates without estimates after actual builds. Weekly maintainer review adjusts ready queue, budgets and risk decisions.
