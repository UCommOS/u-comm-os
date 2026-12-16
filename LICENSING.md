# Licensing

The direction was decided by the owner and is recorded in
[ADR-0005](docs/adr/0005-licensing-dco-and-ai-provenance.md). It has **not** had a
professional legal review; get one before broad distribution.

## What is under which licence

| Content | Licence | Where the licence is stated |
|---|---|---|
| Original source code: the Rust crates, the scripts, the CI workflows and the package configuration. README files inside code directories, such as `scripts/github/README.md`, follow their directory | `MIT OR Apache-2.0` | [REUSE.toml](REUSE.toml); texts in [LICENSE-MIT](LICENSE-MIT) and [LICENSE-APACHE](LICENSE-APACHE) |
| Trivial repository configuration: `.gitignore`, `.gitattributes`, `.editorconfig`, `Cargo.lock` | `CC0-1.0` | [REUSE.toml](REUSE.toml); text in [LICENSES/CC0-1.0.txt](LICENSES/CC0-1.0.txt) |
| Documentation: these top-level pages, `docs/`, `plans/` | `CC-BY-4.0` | [REUSE.toml](REUSE.toml); text in [LICENSES/CC-BY-4.0.txt](LICENSES/CC-BY-4.0.txt) |
| The planning pack of 2026-12-11 (`MASTER_PLAN.md`, `AGENTS.md`, `docs/01`–`09`, the ADR register, the backlog) | `CC-BY-4.0` | imported unchanged on 2026-12-16, checksums of the import in [docs/SEED_SHA256SUMS](docs/SEED_SHA256SUMS); later changes go through reviewed pull requests |
| The licence texts in [LICENSES/](LICENSES/) and the two root `LICENSE-*` files | their own terms | not covered by the project licence |

`REUSE.toml` is machine-readable: `reuse lint` in the `license-security` check fails
when a file has no copyright and licence information.

## Contributing

- Contributions are inbound under the same terms as outbound: `MIT OR Apache-2.0`
  for code and `CC-BY-4.0` for documentation. There is no contributor licence
  agreement.
- Every commit carries the author's sign-off under the Developer Certificate of
  Origin 1.1 (`git commit -s`), see [CONTRIBUTING.md](CONTRIBUTING.md).
- A sign-off does not settle AI copyright or licensing questions. Generated code
  is reviewed for licence and provenance like any other contribution
  ([AI_POLICY.md](AI_POLICY.md)).

## Third-party code and components

- **Copied or translated code keeps its own licence.** The project default does
  not apply to it. It is recorded in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- **System components keep their own licences.** When the platform layer arrives, its
  upstream components keep their licences and notices: Omarchy (MIT), the Linux
  kernel (GPL-2.0-only with exceptions), Wine (LGPL-2.1-or-later), Darling
  (GPL-3.0 family plus per-component licences), Proton and its bundled
  dependencies (verified individually). They are distributed with the images as
  separate packages with their notices, not merged into the Rust crates. Whether
  they are legally separate works is not asserted here; that question belongs to
  the legal review
  ([docs/06](docs/06-repository.md), [CLEAN_ROOM.md](CLEAN_ROOM.md)).
- **Licensing questions about clean-room work** are governed by
  [CLEAN_ROOM.md](CLEAN_ROOM.md).

## Dependency allow-list for the Rust workspace

Enforced by cargo-deny in the `license-security` check ([deny.toml](deny.toml)).
A dependency under any other licence, including MPL, LGPL and GPL, fails CI until
an accepted ADR extends this list:

| SPDX identifier | Typical use |
|---|---|
| `MIT` | most Rust crates |
| `Apache-2.0` | most Rust crates, the Rust toolchain |
| `Apache-2.0 WITH LLVM-exception` | compiler-related crates |
| `BSD-2-Clause`, `BSD-3-Clause` | small utility crates |
| `ISC` | cryptographic and encoding crates |
| `Zlib` | compression crates |
| `Unicode-3.0` | Unicode data crates |
| `CC0-1.0` | data and test fixtures |

Dependencies come from crates.io only. No other registry and no git source is
allowed ([deny.toml](deny.toml), `[sources]`).

## Trademarks

"UCommOS" as a name, and any logo or artwork, are not covered by the licences
above. UCommOS is not affiliated with Omarchy, Arch Linux, Wine, Valve, Apple,
Google, the Darling project or the OpenHarmony project; their names are used only
to refer to their projects.

## Not legal advice

This file records the project's practice. It is not legal advice, and open-source
licensing of an operating-system distribution has obligations (notices, source
offers, trademarks) that are reviewed again before the first release
([docs/06](docs/06-repository.md), [docs/02](docs/02-platform.md)).
