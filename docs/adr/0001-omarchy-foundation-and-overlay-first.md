# ADR-0001: Omarchy as the foundation, extended overlay-first

| | |
|---|---|
| Status | Accepted |
| Owner | desmondc9 |
| Date | 2026-12-16 |
| Decided in | M0 spec, decision D1 (`plans/2026-12-11-1544-m0-foundation/spec.md` §13) |

## Context

UCommOS needs a complete Linux desktop to build on: kernel, package base,
installer, update path and a working graphical session, on two CPU architectures.
The product goal is a unified application experience across operating systems and
architectures, not a new desktop. Building and maintaining a distribution from raw
pieces would consume the first years of the project with work that is not its
differentiator.

[Omarchy](https://omarchy.org/) provides that desktop today, is MIT-licensed, and
since release 4.6 ships x86 and ARM installer images.

## Alternatives

1. **Assemble a distribution from Arch Linux or another base by hand.** Full
   control, but the project would own packaging, installer and update engineering
   for two architectures before the first line of its actual product exists.
2. **Fork Omarchy and carry a full downstream distribution.** Fastest start, but
   every upstream improvement becomes a merge and the two trees diverge.
3. **Build on Omarchy as an overlay** (chosen).

## Decision

Omarchy is the foundation. UCommOS is an **overlay** on it:

- supported packages, plugins and configuration;
- its own `ucomm-*` packages and its own branding and distribution identity;
- a minimal, documented downstream patch series with provenance, kept only where
  Omarchy has no supported integration surface.

UCommOS does not create a new kernel, compositor, package manager or distribution
infrastructure. The Linux kernel is inherited from the validated upstream hardware
profile. Installation never runs an unpinned remote script as root.

The exact upstream release, commit and asset checksums are **not** decided here;
selecting and locking them is story `S01.01.01` (milestone M1).

## Consequences

- The project starts from a working desktop and keeps following upstream updates;
  the maintenance surface stays small.
- UCommOS depends on Omarchy's release cadence and hardware profile. The package,
  kernel, firmware and boot-path differences between x86_64 and aarch64 have to be
  inventoried and handled with per-architecture overrides.
- Overlay-first bounds what UCommOS may change. A change it needs upstream is first
  an upstream contribution under Omarchy's rules, and only then a documented
  downstream patch.
- Source licence and trademark are different things: Omarchy's code is MIT, its
  name and artwork are not granted by that licence. UCommOS uses its own identity
  and claims no affiliation.
- Nothing is validated yet. No image has been built and no device has booted
  UCommOS; milestone M0 is not accepted.

## Evidence

- [docs/01-architecture.md](../01-architecture.md), [docs/02-platform.md](../02-platform.md)
- [docs/09-sources.md](../09-sources.md): Omarchy upstream is MIT, default branch
  `quattro`, release `v4.6.1` of 2026-12-10 at the time of writing — an indicator,
  not a baseline lock.
