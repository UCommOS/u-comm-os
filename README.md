# UCommOS

UCommOS is a community-driven, Linux-kernel-based operating system built on
[Omarchy](https://omarchy.org/), with the goal of a unified application experience
across operating systems and CPU architectures: the same applications on x86_64 and
ARM64, whether they were built for Linux, Windows or macOS. It is Rust-first (not
Rust-only) and reuses upstream projects instead of rewriting them.

## Status

**Pre-alpha.** The foundation is being built; nothing is supported yet. There are
no installable images, no supported devices and no compatibility claims for any
application or operating system.

| Area | State |
|---|---|
| Repository, governance, licensing, backlog tooling, continuous integration | being put in place (milestone M0, not yet accepted) |
| Starter Rust workspace | the `ucomm` command answers `--version` and `--help`; nothing else |
| Omarchy-based images and boot tests | not started (M1) |
| Application runtime and cross-architecture execution | not started (M2) |
| Windows, macOS and mobile compatibility | not started (M3 to M5) |

The roadmap and its acceptance gates are in [docs/05-roadmap.md](docs/05-roadmap.md).
The live backlog is on [GitHub Issues](https://github.com/UCommOS/u-comm-os/issues);
synchronising [Project #1](https://github.com/orgs/UCommOS/projects/1) is story
`S00.02.02`.

## Support matrix

Nothing is supported yet. These are the targets of the roadmap; a cell becomes
"supported" only when the release gate of its milestone is accepted with evidence.

| Host | Linux x86_64 | Linux ARM64 | Windows x86_64 | Windows ARM64 | macOS | Android | iOS/iPadOS |
|---|---|---|---|---|---|---|---|
| x86_64 | M1 | M2 | M3 | M3 | M4 | M5 | M5 |
| aarch64 | M2 | M1 | M3 | M3 | M4 | M5 | M5 |

The milestone in a cell is the earliest planned, never a verified result. Scope
and exclusions: [docs/01-architecture.md](docs/01-architecture.md).

## Develop

You need git, [rustup](https://rustup.rs/) (the repository pins its toolchain),
Python 3.10 or newer and, for the backlog tooling, the `gh` CLI.

```sh
git clone https://github.com/UCommOS/u-comm-os.git
cd u-comm-os
cargo run -- --version
cargo fmt --all -- --check
cargo clippy --locked --all-targets -- -D warnings
cargo test --locked --all-targets
sh scripts/ci/tool_tests.sh
```

## Repository layout

```text
MASTER_PLAN.md  AGENTS.md            plan index and the entry point for contributors and agents
CONTRIBUTING.md GOVERNANCE.md SECURITY.md AI_POLICY.md CLEAN_ROOM.md
LICENSING.md    THIRD_PARTY_NOTICES.md   REUSE.toml  LICENSES/
Cargo.toml  Cargo.lock  rust-toolchain.toml  deny.toml
crates/ucomm-cli/                    the `ucomm` command (starter crate)
scripts/ci/                          CI scripts and their tests
scripts/github/                      the backlog importer and its tests
docs/                                architecture, platform, roadmap, backlog, decision records
plans/                               spec and implementation plans of each task
```

Directories for the platform layer, the runtimes and the conformance suites are
created when their stories start, not before ([docs/06-repository.md](docs/06-repository.md)).

## Documentation

Start with [MASTER_PLAN.md](MASTER_PLAN.md). Decisions are recorded in
[docs/adr](docs/adr/README.md); the backlog with its epics, features and stories is
in [docs/backlog](docs/backlog/README.md).

## Contributing, security, licence

- Contributions: [CONTRIBUTING.md](CONTRIBUTING.md) and [AI_POLICY.md](AI_POLICY.md)
- Security reports: [SECURITY.md](SECURITY.md)
- Licence: original code is `MIT OR Apache-2.0`, documentation `CC-BY-4.0`;
  details in [LICENSING.md](LICENSING.md)
