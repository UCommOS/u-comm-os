# 02 — Omarchy base and dual-architecture platform

[Master index](../MASTER_PLAN.md)

## Baseline decision

Use upstream [Omarchy](https://omarchy.org/) ([source](https://github.com/omacom/omarchy)) rather than starting a distribution from raw Linux. DHH announced 4.6 on 2026-12-02 with x86 and ARM installer images and specific hardware families. Start evaluation from v4.6.x; resolve an exact stable tag/commit and signed/checksummed assets at execution time. Do not follow an unpinned edge branch. The upstream license is described as MIT; verify the exact tag and every bundled package. Source and trademark/branding rights are different.

## Platform strategy

- Overlay-first: use supported packages/plugins/config, own `ucomm-*` packages and branding, minimal downstream patch series with provenance. Do not run arbitrary remote bootstrap scripts as root. Audit install scripts, package keys, image checksums and source URLs. Preserve underlying package signatures.
- x86_64 and aarch64 use their upstream-specific package repositories, kernels, firmware and boot paths. Inventory package differences and exceptions; use a shared manifest plus per-platform overrides. Never mix x86 and ARM packages or assume all ARM machines use the same firmware.
- Record `upstream.lock` with commit, release assets/checksums, package versions and signed repository snapshots or equivalent retained inputs, build tools, build container digests, key fingerprints, hardware profile and date. Rolling repositories cannot ensure reproducibility without retained inputs; if bit-identical builds are infeasible, document variance and prove repeatable manifests.
- Proposed reference targets: x86_64 UEFI Intel/AMD VM plus one physical UEFI PC; ARM64 VM where official generic images/boot support work, plus one explicitly supported physical device (e.g. Raspberry Pi 4 or DGX Spark after checking supported configuration). Actual board chosen by maintainer based on availability. Apple Silicon, Snapdragon variants and other ARM devices are separate profiles, not automatically supported. No assumption of KVM or GPU acceleration on hosted runners.
- Use QEMU UEFI/appropriate firmware and disposable disks for headless boot tests; software emulation is acceptable for smoke tests if native runner virtualization is unavailable. Verify graphical session separately on a supported native/accelerated VM or physical device. Build scripts must not modify the host disks. Installation tests use scratch devices with explicit target assertions.

## Build deliverables and acceptance

| Stage | Required evidence |
|---|---|
| Upstream baseline | native `uname -m`, OS release, kernel, package inventory, desktop screenshot/log and upstream release digest on each reference profile |
| Overlay | shared branding, UCommOS CLI package, desktop/terminal launch, login and shutdown; upstream updates continue to work in disposable tests |
| Image build | documented bootable image per target/profile, build ID, source lock, checksums, SBOM, install guide and signature/attestation |
| Verification | clean install, reboot, usable GUI + native ELF fixture, networking, storage, user login, no failed essential services; upgrade N-1→N and rollback/recovery on each supported profile |
| Release | exact tested hardware/VM matrix, known failures, recovery instructions, owner-approved promotion; distinguish VM-tested from physical-device-tested |

Use native dual-ISA CI for Rust/packages, with image jobs separately budgeted and serialized where necessary. Do not use GitHub-hosted runner labels as evidence of physical GPU support. Large image assets may exceed hosted runner disk/release limits; choose trusted dedicated image builder or verified external distribution with integrity manifests. Provide a dry-run install option and test upgrades without deleting user data. Keep Secure Boot as a separate hardware-specific verified feature, never require disabling protections on a real user machine to pass tests.
