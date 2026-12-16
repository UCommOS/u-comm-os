# 07 — Compatibility roadmap and test strategy

[Master index](../MASTER_PLAN.md)

## Cross-ISA first-class, implementation after boot

M2 uses native Linux ELF fixtures as smallest vertical slice. FEX/Box64 x86_64→ARM64: validate guest sysroot, dynamic libraries, CPU flags, memory model, signals, threading and performance. QEMU user ARM64→x86_64: validate sysroot, dynamic linker, syscalls and page sizes; whole user-space runtime may be translated. Avoid system-wide binfmt registration until explicit approval; use scoped launch. Differentiate user-mode translation from full-system VM. Native same-ISA avoids CPU translation but still needs correct ABI. Publish exact version + host/guest matrix and benchmark workload; no synthetic percentage as compatibility claim.

## Windows M3

Reuse Wine as general runtime; Proton as gaming-oriented adapter under its actual runtime/launcher assumptions. Keep per-app prefixes, select ARM64 Wine for ARM64 guests, evaluate Wine ARM64EC/FEX on ARM64 hosts and ARM64 Wine under QEMU user on x86_64; do not presume universal support. Test PE imports, GUI and CLI, file handling, synchronization, ABI/SEH/TLS; include DXVK/VKD3D with tested GPU capability. Run Wine conformance binaries as external fixtures with original LGPL notices; compare on licensed real Windows (x64/ARM64 where available) and Wine/UCommOS. Distinguish expected failures, skips, unsupported and actual pass. Wine upstream contribution restrictions must be rechecked before sending AI changes; keep downstream patches minimal and separately licensed.

## macOS M4

Reuse Darling and legal open-source Darwin components; verify ARM64 and x86_64 support per pinned version. Mach-O universal slices, dyld, ObjC/Swift, Foundation/AppKit, signals, Mach IPC and native library bridging require targeted tests. CLI before GUI; DBT combinations are research, not promised. Reference macOS on legally authorized hardware/VM environments only. No redistribution of proprietary macOS frameworks/apps without permission. Metal work is bounded by upstream capability, not a promise of Final Cut Pro/Xcode support.

## Mobile M5: Android AND iOS in the same milestone

Shared interfaces: app bundle inspector, lifecycle, touch/input and orientation, permission prompts, storage portals, audio/notification, display composition, per-app isolation. Android and iOS teams begin concurrently; neither depends on the other achieving mature compatibility.

- Android: evaluate Waydroid on both hosts (binder/kernel support, container userspace, GPU, networking, APK signing). Guest-native libraries constrain ISA; evaluate lawful translator integrations separately. Validate own open-source APK, install, launch, input, persistence and uninstall. No guarantee of Play services or certified device features.
- iOS/iPadOS: evaluate touchHLE (early iOS, HLE, not modern general IPA support), Darling's reusable Darwin components and independent clean-room UIKit/lifecycle feasibility. Start with lawful freely redistributable fixtures or self-authored test apps; document target OS/ISA/framework subset. Legacy 32-bit guest is optional research, not another host architecture. Modern ARM64 IPA execution is a separate feasibility experiment; DRM, signing, attestation and private services are constraints, not bypass targets. If modern support fails, deliver a documented blocker and limited verified proof rather than mislabeling support. Do not embed iOS system images or decrypted copyrighted apps.
- OpenHarmony/HarmonyOS M6: investigate ArkCompiler, ArkUI-Linux/FangTian, XTS/ACTS and container options; distinguish OpenHarmony from proprietary commercial HarmonyOS. Reuse licensed source and test fixtures.

## Test result schema and dashboard

Each run records commit, OS/runtime version, host/guest ISA, reference hardware/VM, kernel/page size, graphics stack, artifact digest, test ID, expected/observed result, duration and status (`pass`, `fail`, `skip`, `unsupported`, `not-run`, `expected-fail`). Keep evidence paths and fixture license. Report executed denominator, skipped count, application workflow coverage separately; no global compatibility percentage from partial tests. Native CI covers safe Rust, fuzz and property tests; real OS lab covers integration; release validates physical devices as available. Failures generate deduplicated stories under AI policy. Never make reference Windows/macOS labs accessible to untrusted PR code with credentials.
