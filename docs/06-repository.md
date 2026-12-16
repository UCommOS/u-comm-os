# 06 — Repository layout, licensing and governance

[Master index](../MASTER_PLAN.md)

Recommended monorepo: overlay and orchestration rather than wholesale upstream source duplication. Existing repository content wins unless reviewed changes are approved. Create minimal folders as work begins, not hundreds of empty stubs.

```text
u-comm-os/
  MASTER_PLAN.md                  # plan index
  AGENTS.md                       # standing agent instructions
  README.md                       # public mission and actual supported matrix
  CONTRIBUTING.md  GOVERNANCE.md  SECURITY.md  AI_POLICY.md  CLEAN_ROOM.md
  LICENSES/                       # SPDX license texts, component-specific
  LICENSING.md  THIRD_PARTY_NOTICES.md  REUSE.toml
  Cargo.toml  Cargo.lock  rust-toolchain.toml
  docs/{01-architecture.md,...,backlog/,adr/}
  platform/
    omarchy/{upstream.lock,profiles/,overlay/,patches/,packages/}
    image/{build/,test/,manifests/}
  crates/
    ucomm-cli/  ucomm-core/  binary-inspector/  execution-planner/
    runtime-api/  architecture-api/  runtime-manager/  sandbox/
  runtimes/{native,wine,proton,darling,android,ios,harmony}/
  execution/{native,fex,box64,qemu,abi}/
  graphics/{dxvk,vkd3d,metal}/
  desktop/{integration,portals,launchers}/
  third-party/{sources.lock,notices/,patches/}
  conformance/{fixtures,linux,windows,macos,cross-isa,mobile}/
  agents/{skills,policies,schemas,workflows}/
  scripts/{bootstrap,build,ci,github}/
  .github/{workflows,ISSUE_TEMPLATE,CODEOWNERS,pull_request_template.md}
```

M0 creates plan/docs, policy, starter Cargo workspace and minimal CI only; M1 adds platform, agent workflow and build/test directories. M2+ creates runtime crates/adapters only as stories require. Use lock files and upstream-specific builds (Cargo, Make, CMake, Meson etc.); no vendoring without provenance/need. Prefer tracked patch series; verify upstream merge policies. Separate runtime packages, IPC boundaries and version contracts; architecture boundaries do not automatically settle legal derivative-work questions.

## License and provenance (proposed default)

Independent original user-space code: `MIT OR Apache-2.0`; docs proposed CC-BY-4.0; Omarchy MIT notices preserved; Linux GPL-2.0-only and applicable exceptions; Wine LGPL-2.1-or-later; Darling GPL-3.0 family plus per-component licenses; Proton and all bundled dependencies individually verify. Do not apply the default to copied/translated code. Obtain actual license texts from authoritative sources, record copyrights and SPDX, maintain SBOM and source-offer/distribution compliance. Verify trademarks and artwork separately; use UCommOS identity and no claim of affiliation. Maintain clean-room source ledger and DCO 1.1 human sign-off; DCO does not solve AI copyright or licensing issues. Record generated code provenance and human review. No leaked proprietary sources or unauthorized test binaries. Seek expert legal review before broader distribution if uncertain.

## Governance

Owner approves product direction, risk policy, permissions, budget, release promotion and major ADRs. Maintainers own components; reviewers must be independent. Contributors (human or AI-assisted) use same standards. CODEOWNERS protects platform/boot/install, unsafe/FFI, security, policy, CI, dependencies and release files; use actual verified GitHub teams/users rather than invented handles. Use GitHub Security Advisories/private reporting for vulnerabilities. Define maintainer succession and escalation path as community grows. No public PR for undisclosed security bugs. Record policy changes in ADR and protected PR.
