# ADR-0002: x86_64 and aarch64 as the only initial host architectures

| | |
|---|---|
| Status | Accepted |
| Owner | desmondc9 |
| Date | 2026-12-16 (owner requirement; recorded as an ADR at M0) |

## Context

An operating-system image is tied to a CPU architecture: kernel, firmware, boot
path, package repository and the instruction set every binary is compiled for.
Each additional host architecture multiplies the build, test and hardware
validation work and needs real reference devices.

## Alternatives

1. **x86_64 only.** Smallest effort, but abandons the ARM64 desktops and
   single-board computers the project is meant to serve.
2. **x86_64, aarch64 and further architectures such as RISC-V from the start.**
   Broad, but none of the additional architectures has a validated upstream image
   or reference hardware today.
3. **x86_64 and aarch64 only** (chosen).

## Decision

The initial host architectures are **x86_64 and aarch64 (ARM64) only**. No other
host architecture is part of the initial roadmap.

Both architectures are equal citizens from the start: every code change is built
and tested natively on both, and the first release requires bootable images for
both.

## Consequences

- Continuous integration runs on native `x86_64` and `aarch64` runners for every
  change; a check that passes on one architecture only is not green.
- Each architecture gets its own package inventory, kernel, firmware and boot
  path, described by a shared manifest plus per-architecture overrides.
- Reference hardware is chosen per architecture by the maintainer (stories
  `S01.01.01`, `S01.02.01`, `S01.03.01`). Other ARM devices are separate profiles
  and are not supported by implication.
- RISC-V and other architectures can be added later through a new ADR once an
  upstream image and reference hardware exist.
- Guest architectures are a different matter: running binaries of other
  architectures is covered by [docs/07](../07-compatibility.md) and is not a host
  decision.

## Evidence

- [MASTER_PLAN.md](../../MASTER_PLAN.md) §1, [docs/01-architecture.md](../01-architecture.md),
  [docs/02-platform.md](../02-platform.md), [docs/05-roadmap.md](../05-roadmap.md)
