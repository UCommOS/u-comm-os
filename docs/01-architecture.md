# 01 — Vision and architecture

[Master index](../MASTER_PLAN.md)

## Product differentiation

Omarchy provides the Linux desktop, packages, installation and update foundation. UCommOS adds a unified application manager, capability-driven runtime orchestration, cross-ISA execution, isolation and measurable compatibility. Avoid creating a new kernel, compositor, package manager or Linux distribution infrastructure from scratch. Use Omarchy/Arch's supported package and desktop integration surfaces; build a separate overlay and distribution identity. Linux kernel is inherited from the validated upstream hardware profile, not arbitrarily replaced by LTS.

```mermaid
flowchart TD
  U[Omarchy desktop / UCommOS CLI] --> A[Application manager / installer]
  A --> I[Binary and bundle inspector]
  I --> P[Execution planner: OS ABI, guest ISA, host ISA, capabilities]
  P --> R[Runtime adapters: native / Wine / Proton / Darling / future mobile]
  P --> T[Execution backends: native / FEX / Box64 / QEMU]
  R <--> T
  R --> S[Sandbox, portals, lifecycle and graphics adapters]
  T --> S
  S --> O[Omarchy packages, Wayland, PipeWire, Linux kernel]
  O --> H[x86_64 or aarch64 reference hardware]
```

The graph is logical, not a mandatory serial call chain. Some runtimes require translator-specific ABI integration or their own sandbox; do not treat combinations as interchangeable. Graphics: reuse Vulkan/Mesa, DXVK/VKD3D-Proton and verified Darling components; never claim Metal parity. Prefer CLI/process interfaces and versioned IPC, then narrowly scoped C ABI/FFI only where needed. Separate guest pointer width, CPU ISA, OS ABI, binary format and runtime architecture.

## Interface contracts (proposed)

- `ArtifactDescriptor`: format, OS ABI, available ISA slices, entry point, dependencies, trust metadata, package ID. Never execute input during inspection; bound parsing sizes and archive expansion.
- `HostCapabilities`: ISA, kernel/page size, display, GPU features, CPU flags, virtualization/container capabilities, available runtime versions.
- `RuntimeBackend`: probe, plan, prepare, launch, stop, cleanup. `ArchitectureBackend`: supported guest/host ISA/ABI, runtime coupling, page size, translation method, limitations. Capabilities include `supported`, `experimental`, `unavailable`, `unknown` and evidence/version.
- `ExecutionPlan`: artifact digest, chosen runtime and translator, paths, sandbox permissions, graphics/audio backend, environment allowlist, resource limits, reasons and diagnostics. Plan is pure; explicit prepare/run actions may change state. Unsupported combinations fail closed.
- `ucomm inspect`, `ucomm plan --json`, `ucomm doctor`, `ucomm run`, `ucomm runtime list`, `ucomm compatibility test`. Use safe arguments, never shell interpolate untrusted paths. Per-app prefix and data separation.

## Scope matrix (targets, not verified support)

| Guest | x86_64 host | aarch64 host | Milestone |
|---|---|---|---|
| Linux x86_64 | native | FEX primary; Box64 alternative | M1 native / M2 cross |
| Linux ARM64 | QEMU user + guest sysroot | native | M1 native / M2 cross |
| Windows x86_64 | Wine, Proton when appropriate | Wine+FEX/ARM64EC integration; Box64 fallback if validated | M3 |
| Windows ARM64 | QEMU user + ARM64 Wine, experimental | ARM64 Wine | M3 |
| Windows x86 32-bit | WoW64 | WoW64 + tested translator | M3 research/optional |
| macOS x86_64 | Darling | Darling + validated DBT, research | M4 |
| macOS ARM64 | Darling + validated DBT, research | ARM64 Darling, validate | M4 |
| Android | Waydroid where supported; native lib ISA constraints | Waydroid where supported | M5 |
| iOS/iPadOS | independent HLE research; no broad claim | independent HLE research; no broad claim | M5 |
| OpenHarmony/HarmonyOS | research | research | M6 |

Only x86_64/aarch64 host builds are supported. x86/ARM32 guest support is separate and not required for the first OS release. Same ISA does not guarantee ABI or application compatibility. App bundle type alone does not prove executable format. Windows kernel drivers, anti-cheat, DRM, device attestation, proprietary service availability and unrestricted mobile app support are explicitly excluded from compatibility promises. No bypass of platform protections or use of unauthorized assets.
