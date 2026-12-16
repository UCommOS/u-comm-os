# Implementation — Phase 4: starter Rust workspace

| | |
|---|---|
| Goal | A pinned, minimal, dependency-free Cargo workspace whose CLI compiles and tests natively on x86_64 and aarch64 (story **S00.02.01**, risk R1) |
| Depends on | Phase 3 (license policy for `deny.toml` and REUSE annotations) |
| Estimate | 1 SP · ≤ 0.5 day |
| Covers in spec | §4.4, K4 |

## Tasks (tests first)

- [x] T1 Pin the toolchain: check the newest stable channel that `rustup` provides for both
      `x86_64-unknown-linux-gnu` and `aarch64-unknown-linux-gnu`; write `rust-toolchain.toml`
      (`channel = "<exact version>"`, `components = ["rustfmt", "clippy"]`, `profile = "minimal"`).
      Toolchains are installed only through `rustup`.
- [x] T2 Workspace files (table below). Create `crates/ucomm-cli` with `src/lib.rs` tests for
      `version_line()` and `target_triple()` and `tests/cli.rs` for the binary; run `cargo test` → fails
      (no implementation) → implement → green.
- [x] T3 `cargo generate-lockfile`; confirm `Cargo.lock` lists no third-party package.
- [x] T4 Local checks, all on the workstation (x86_64):
      `cargo fmt --all -- --check` · `cargo clippy --locked --all-targets -- -D warnings` ·
      `cargo test --locked --all-targets` · `cargo deny --locked check`.
- [x] T5 Commit (`feat(ucomm-cli): …`, signed-off). The aarch64 half of AC3 is proven by Phase 5's CI run.

## File changes

| File | Content |
|---|---|
| `Cargo.toml` | `[workspace]` `resolver = "3"`, member `crates/ucomm-cli`, `[workspace.package]` edition 2024, `rust-version`, `version = "0.0.0"`, license `MIT OR Apache-2.0`, repository; `[workspace.lints.rust] unsafe_code = "deny"` |
| `Cargo.lock` | Generated, committed |
| `rust-toolchain.toml` | Exact channel (T1) |
| `deny.toml` | `advisories` (vulnerable/yanked), `licenses` allow-list = `LICENSING.md`, `sources` (unknown registry and git denied) |
| `crates/ucomm-cli/Cargo.toml` | `name = "ucomm-cli"`, `[[bin]] name = "ucomm"`, `publish = false`, lints inherited |
| `crates/ucomm-cli/src/lib.rs` | `pub const VERSION`, `pub fn version_line() -> String`, `pub fn target_triple() -> &'static str`; unit tests |
| `crates/ucomm-cli/build.rs` | passes the target triple to the crate at compile time (`cargo:rustc-env`), so no dependency is needed for it |
| `crates/ucomm-cli/src/main.rs` | `--version` → stdout `ucomm <version> (<triple>)`, exit 0; `--help` or `-h` → usage, exit 0; anything else, including an argument that is not UTF-8 → usage on stderr, exit 2 |
| `crates/ucomm-cli/tests/cli.rs` | Integration tests through `env!("CARGO_BIN_EXE_ucomm")` |

## Interface schema (consumed by CI and by M2's `doctor`)

| Field | Value |
|---|---|
| Binary | `ucomm` |
| `--version` output | `ucomm 0.0.0 (<target triple>)`, one line, LF |
| Exit codes | `0` success · `2` usage error |
| Workspace lint | `unsafe_code = "deny"` |

## Verification

```sh
cargo fmt --all -- --check
cargo clippy --locked --all-targets -- -D warnings
cargo test --locked --all-targets
cargo metadata --locked --format-version 1 | jq '.packages | length'   # 1 (the workspace crate only)
cargo run --quiet -- --version
```

## Stop conditions

The pinned channel is unavailable for either target; a third-party dependency would be required.

## Progress (2026-12-16)

| Task | Evidence |
|---|---|
| T1 | `rustup check`: stable 1.99.1 → **1.100.1** available; the official 1.100.1 channel manifest lists `x86_64-unknown-linux-gnu` and `aarch64-unknown-linux-gnu`. Installed as a separate toolchain through rustup from a mirror whose manifest is byte-identical to the official one (sha256 `5b7037ae…d273`). `rustc 1.100.1 (20ddd0171 2026-11-25)` |
| T2 | commit `2584faa`: tests first (5 unit tests failed against stubs, the integration tests failed against an empty `main`), then the implementation; 5 unit and 5 integration tests pass (the fifth covers an argument that is not UTF-8, added after the second review) |
| T3 | `Cargo.lock` lists one package, the workspace crate; `cargo metadata --locked` → 1 package |
| T4 | on the workstation (x86_64): `cargo fmt --all -- --check` clean; `cargo clippy --locked --all-targets -- -D warnings` clean; `cargo test --locked --all-targets` 10 passed; `cargo deny --locked check`: advisories, bans, licenses, sources ok; `cargo run -- --version` → `ucomm 0.0.0 (x86_64-unknown-linux-gnu)`; usage error exits 2 |
| T5 | commit `2584faa`; the aarch64 half of AC3 is proven by the CI run of Phase 5 |
