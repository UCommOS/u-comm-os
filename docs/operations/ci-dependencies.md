# CI dependencies

Everything the continuous integration of this repository depends on beyond its
own files, with the exact version that runs. Every entry was audited before its
first use on 2026-12-16. A version changes only through a pull request that
updates this table together with the workflow.

## The one third-party action

| Name | Version | Commit SHA | Source | Licence | Used for |
|---|---|---|---|---|---|
| `actions/checkout` | v7.0.1 | `3d3c42e5aac5ba805825da76410c181273ba90b1` | [actions/checkout](https://github.com/actions/checkout) | MIT | checking out the repository in every job |

Audit: at that SHA the action is a Node 24 action (`dist/index.js`). Inputs used:
`persist-credentials: false` in every job, and `fetch-depth: 0` in the `policy`
job only, because the DCO check reads the commit range of the pull request. No
other input is set; the action receives only the read-only `contents: read`
token.

## Tools installed inside jobs

Installed with an exact version; binaries are checked against a sha256 that was
compared with the file the publisher attaches to the release.

| Name | Version | Integrity | Source | Licence | Used for |
|---|---|---|---|---|---|
| REUSE tool | 6.3.0 | exact version from PyPI | [fsfe/reuse-tool](https://github.com/fsfe/reuse-tool) | Apache-2.0 OR CC-BY-SA-4.0 OR GPL-3.0-or-later | `reuse lint` in `license-security` |
| zizmor | 1.33.1 | exact version from PyPI | [zizmorcore/zizmor](https://github.com/zizmorcore/zizmor) | MIT | offline audit of the workflows in `policy` || actionlint | 1.7.12 | tarball sha256 `8aca8db96f1b94770f1b0d72b6dddcb1ebb8123cb3712530b08cc387b349a3d8` | [rhysd/actionlint](https://github.com/rhysd/actionlint) | MIT | workflow syntax and runner labels in `policy` |
| cargo-deny | 0.22.3 | tarball sha256 `f035cdae94653ba549241b4ef9e442b35649e9f7f5c1ee462381571763a9ff8c` | [EmbarkStudios/cargo-deny](https://github.com/EmbarkStudios/cargo-deny) | MIT OR Apache-2.0 | advisories, bans, licences and sources in `license-security` |
| Rust toolchain | 1.100.1 | pinned in `rust-toolchain.toml`; the runner's rustup verifies every component against the channel manifest | [rust-lang/rust](https://github.com/rust-lang/rust) | MIT OR Apache-2.0 | every job that runs cargo |

Network destinations of a run: GitHub (actions, release downloads, the advisory
database of cargo-deny), PyPI (zizmor and REUSE) and `static.rust-lang.org`
(rustup fetches the pinned toolchain's manifest and components there; their
hashes are not recorded in this repository, the pin is the version). No secrets
are passed to any of them.

## Why tools are installed directly instead of through actions

`fsfe/reuse-action` builds on the floating image tag `fsfe/reuse:6`, so pinning
the action's commit would not pin the REUSE version. `cargo-deny-action` ships
cargo-deny 0.22.2 and downloads it without a checksum check. Installing the tools
in the job keeps the versions exact and leaves `actions/checkout` as the only
third-party code that runs with a token.

## Runners

| Label | Image | Used by |
|---|---|---|
| `ubuntu-24.04` | GitHub-hosted x86_64 runner | `policy`, `format-lint`, `test-x86_64`, `license-security` |
| `ubuntu-24.04-arm` | GitHub-hosted aarch64 runner | `test-aarch64` |

Both come with rustup and Python 3.12. The `test-*` jobs assert the native
architecture with `uname -m`, so a mislabelled runner fails instead of passing.

## Not part of the pipeline

The Python packages `reuse` and `zizmor` are installed by exact version, but
their own dependencies are resolved at install time from PyPI. Hash-pinning the
whole set is a follow-up of story `S03.01.02`, together with CodeQL.
