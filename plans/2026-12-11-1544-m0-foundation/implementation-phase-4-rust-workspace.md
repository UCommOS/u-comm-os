# Implementation — Phase 4: starter Rust workspace

| | |
|---|---|
| Goal | A pinned, minimal, dependency-free Cargo workspace whose CLI compiles and tests natively on x86_64 and aarch64 (story **S00.02.01**, risk R1) |
| Depends on | Phase 3 (license policy for `deny.toml` and REUSE annotations) |
| Estimate | 1 SP · ≤ 0.5 day |
| Covers in spec | §4.4, K4 |

## Tasks (tests first)

- [ ] T1 Pin the toolchain: check the newest stable channel that `rustup` provides for both
      `x86_64-unknown-linux-gnu` and `aarch64-unknown-linux-gnu`; write `rust-toolchain.toml`
      (`channel = "<exact version>"`, `components = ["rustfmt", "clippy"]`, `profile = "minimal"`).
      Toolchains are installed only through `rustup`.
- [ ] T2 Workspace files (table below). Create `crates/ucomm-cli` with `src/lib.rs` tests for
      `version_line()` and `target_triple()` and `tests/cli.rs` for the binary; run `cargo test` → fails
      (no implementation) → implement → green.
- [ ] T3 `cargo generate-lockfile`; confirm `Cargo.lock` lists no third-party package.
- [ ] T4 Local checks, all on the workstation (x86_64):
      `cargo fmt --all -- --check` · `cargo clippy --locked --all-targets -- -D warnings` ·
      `cargo test --locked --all-targets` · `cargo deny --locked check`.
- [ ] T5 Commit (`feat(ucomm-cli): …`, signed-off). The aarch64 half of AC3 is proven by Phase 5's CI run.

## File changes

| File | Content |
|---|---|
| `Cargo.toml` | `[workspace]` `resolver = "3"`, member `crates/ucomm-cli`, `[workspace.package]` edition 2024, `rust-version`, `version = "0.0.0"`, license `MIT OR Apache-2.0`, repository; `[workspace.lints.rust] unsafe_code = "deny"` |
| `Cargo.lock` | Generated, committed |
| `rust-toolchain.toml` | Exact channel (T1) |
| `deny.toml` | `advisories` (vulnerable/yanked), `licenses` allow-list = `LICENSING.md`, `sources` (unknown registry and git denied) |
| `crates/ucomm-cli/Cargo.toml` | `name = "ucomm-cli"`, `[[bin]] name = "ucomm"`, `publish = false`, lints inherited |
| `crates/ucomm-cli/src/lib.rs` | `pub const VERSION`, `pub fn version_line() -> String`, `pub fn target_triple() -> &'static str`; unit tests |
| `crates/ucomm-cli/src/main.rs` | `--version` → stdout `ucomm <version> (<triple>)`, exit 0; `--help` → usage, exit 0; anything else → usage on stderr, exit 2 |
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
