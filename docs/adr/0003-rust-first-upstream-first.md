# ADR-0003: Rust-first, upstream-first, each project's own build system

| | |
|---|---|
| Status | Accepted |
| Owner | desmondc9 |
| Date | 2026-12-16 |
| Decided in | M0 spec, decision D1 |

## Context

UCommOS combines several kinds of software: new user-space logic (application
manager, inspector, planner, runtime orchestration), existing upstream projects
(Omarchy, Wine, Darling, translation layers), and their build systems. It has to
choose a language for new code and an attitude towards upstream code.

## Alternatives

1. **Rewrite upstream components in one language.** Rejected: it discards working,
  tested code and makes every upstream fix a manual port.
2. **C or C++ for new code.** Rejected as the default: memory-safety bugs are the
  dominant class in system software of this kind, and the policy forbids `unsafe`
  without an accepted decision.
3. **Rust for new code, upstream reused as it is** (chosen).

## Decision

- **Rust-first, not Rust-only.** New user-space code is written in Rust. Safe Rust
  is the default for the whole workspace: `unsafe_code = "deny"`. A crate that
  needs `unsafe` or FFI opens an ADR that justifies it and defines ownership and
  failure behaviour.
- **Upstream-first.** An existing project is reused, not rewritten. Upstream code
  is never rewritten only to change its language.
- **Each project keeps its own build system and policy.** Cargo, Make, CMake,
  Meson and so on are used as upstream intends. Lock files are committed; nothing
  is vendored without provenance and need.
- **Dependencies are deliberate.** A new dependency needs a reviewed decision and
  a licence on the allow-list of [LICENSING.md](../../LICENSING.md); sources are
  limited to crates.io.
- System components keep their own licences and are distributed as separate
  packages with their notices ([CLEAN_ROOM.md](../../CLEAN_ROOM.md)). Whether
  they are legally separate works from the Rust crates is not asserted here; that
  question belongs to the legal review that is still open.
- Interfaces between Rust and other components prefer command-line and process
  boundaries, then versioned IPC, and only then narrowly scoped C ABIs
  ([docs/01](../01-architecture.md)).

## Consequences

- The starter workspace is a pinned, dependency-free Cargo workspace with one
  crate, `crates/ucomm-cli`. It has no third-party dependency.
- In CI, `cargo test --locked` runs natively on both host architectures;
  `cargo fmt --check`, `cargo clippy -D warnings` and `cargo deny` run on x86_64.
- Platform integration code (packaging, boot, image build) remains shell, Make or
  whatever Omarchy uses; it is not forced into Rust.

## Evidence

- [MASTER_PLAN.md](../../MASTER_PLAN.md) §1, [docs/01-architecture.md](../01-architecture.md),
  [docs/06-repository.md](../06-repository.md)
- `Cargo.toml`, `deny.toml`, `crates/ucomm-cli` in this repository
