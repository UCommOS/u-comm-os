# Clean-room and lawful-source policy

## 1. The rule

Do not use leaked proprietary code, implementations derived from decompilation,
or unauthorised copyrighted application data anywhere in the project: not in
source, not in tests and fixtures, not in documentation, not in prompts or AI
context ([AGENTS.md](AGENTS.md), [docs/06](docs/06-repository.md)).

## 2. Sources that are allowed

- **Open-source projects under their own licence.** Use them as dependencies or
  documented upstreams and record them in
  [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Omarchy is MIT; Wine is
  LGPL-2.1-or-later; Darling is GPL-3.0-family with per-component licences; each
  bundled dependency of Proton and of the platform layer is verified separately.
- **Documented public APIs and specifications.**
- **Lawful black-box probes** of software you are licensed to run.
- **Fixtures** that are self-authored, or freely redistributable with their
  original licence and notices. Upstream conformance suites (for example the
  Wine tests) run as external fixtures with their original notices
  ([docs/07](docs/07-compatibility.md)).
- **AI model output**, treated like third-party code of unknown origin: it is
  reviewed for licence and provenance before it is accepted
  ([AI_POLICY.md](AI_POLICY.md)).

## 3. The source ledger

Every piece of non-trivial third-party origin — a file, a fixture, a test corpus,
a translated routine, a data set — gets a row in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md): what it is, where it comes from
(URL plus version or commit), its licence (SPDX identifier), how it is used
(dependency, copied, modified, fixture) and the proof (licence file, checksum).

Code copied or translated from another project **does not** take the project's
default licence. It keeps its own.

## 4. Upstream contribution policies

- Respect the contribution policy of each upstream project, including any policy
  on AI-generated contributions. Wine, Proton and Darling are checked for their
  current rules before anything is sent. **No AI contribution goes upstream
  unless it is explicitly allowed and compliant.**
- When upstream will not accept a change, it is kept as a minimal, documented
  downstream patch series with provenance
  ([docs/02](docs/02-platform.md)).
- Code never moves between projects in a way the source licence forbids: GPL
  Darling code does not enter the MIT/Apache Rust crates, and LGPL Wine code
  does not either. Architecture boundaries do not settle legal derivative-work
  questions; ask before combining.
- Use each upstream's own build system and policy. Upstream code is never
  rewritten only to change its language.

## 5. Specific boundaries

- No bypass of DRM, anti-cheat, attestation or platform protections, and no
  unauthorised assets ([docs/01](docs/01-architecture.md)).
- No embedding or redistribution of proprietary system images, frameworks or
  applications ([docs/07](docs/07-compatibility.md)).
- Reference installations of Windows and macOS run only on licensed hardware or
  VMs and never execute untrusted pull-request code with credentials.

## 6. If contamination is suspected

Stop using the material and do not publish it. Report it privately
([SECURITY.md](SECURITY.md)), remove it in a reviewable change, and record the
outcome in the ledger.
