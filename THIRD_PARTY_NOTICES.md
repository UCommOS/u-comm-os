# Third-party notices

The source ledger required by [CLEAN_ROOM.md](CLEAN_ROOM.md) and
[LICENSING.md](LICENSING.md). Every piece of non-trivial third-party origin gets a
row in the table that fits it: what it is, where it comes from, its licence, how it
is used, and the proof.

## 1. Components distributed with UCommOS

None. The project is pre-alpha and ships no image. When the platform layer
arrives (milestone M1), Omarchy and every package it brings are listed here with
their own licences and notices.

## 2. Third-party material stored in this repository

| What | Source | Licence | How it is used | Proof |
|---|---|---|---|---|
| `LICENSES/Apache-2.0.txt` and `LICENSE-APACHE` | [apache.org](https://www.apache.org/licenses/LICENSE-2.0.txt); byte-identical to the copy in [fsfe/reuse-tool](https://github.com/fsfe/reuse-tool) | Apache-2.0 (the licence text itself) | licence text, unchanged | sha256 `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` |
| `LICENSES/MIT.txt` | [SPDX License List](https://github.com/spdx/license-list-data), `text/MIT.txt` | MIT (the licence text itself) | licence text, unchanged | sha256 `b05785f9f18e6716bab63424b11454513b9943a222595b70411009202fc592b5` |
| `LICENSE-MIT` | the same text with the copyright line filled in (`2026 UCommOS contributors`) | MIT | licence text, one line changed | sha256 `af9f7d86857273c7470577110d9eb8aa23c2bff61ef0dcfbdc44960e0043627e`; identical to `LICENSES/MIT.txt` from line 4 on |
| `LICENSES/CC-BY-4.0.txt` | [creativecommons.org](https://creativecommons.org/licenses/by/4.0/legalcode.txt) | CC-BY-4.0 (the licence text itself) | licence text, unchanged | sha256 `9ba9550ad48438d0836ddab3da480b3b69ffa0aac7b7878b5a0039e7ab429411` |
| `LICENSES/CC0-1.0.txt` | [creativecommons.org](https://creativecommons.org/publicdomain/zero/1.0/legalcode.txt); byte-identical to the SPDX License List text and to the copy in [fsfe/reuse-tool](https://github.com/fsfe/reuse-tool) | CC0-1.0 (the licence text itself) | licence text, unchanged | sha256 `a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499` |

The texts were fetched on 2026-12-16. The planning pack under `docs/` is original
content of the project (checksums in [docs/SEED_SHA256SUMS](docs/SEED_SHA256SUMS)),
not third-party material.

## 3. Development tools (not distributed)

The tools used to build and check the repository are not part of any distribution.
Their versions, sources, licences and the commit SHAs of the GitHub Actions used in
CI are inventoried in [docs/operations/ci-dependencies.md](docs/operations/ci-dependencies.md).
