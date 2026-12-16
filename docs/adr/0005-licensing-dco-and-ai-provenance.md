# ADR-0005: Multi-licence project, DCO sign-off and AI provenance

| | |
|---|---|
| Status | Accepted as engineering practice. **Professional legal review is open.** |
| Owner | desmondc9 |
| Date | 2026-12-16 |
| Decided in | M0 spec, decisions D1 and D6 |

## Context

UCommOS combines original code, permissively licensed upstream projects, and
documentation; it will combine GPL and LGPL system components with its own crates;
and it is developed with AI assistance. It needs a default licence for its own
work, a way to know who stands behind each contribution, and a way to know which
contributions were machine-generated.

## Alternatives

1. **One licence for everything** (MIT only, Apache-2.0 only, or a copyleft
   licence). Rejected: code and documentation have different needs, and a copyleft
   default would complicate combining the crates with separately licensed system
   components.
2. **A contributor licence agreement.** Rejected for now: it adds friction for a
   community project and is not required for a permissive outbound licence.
3. **Permissive dual licence for code, CC-BY-4.0 for documentation, DCO 1.1,
   REUSE, and explicit AI provenance** (chosen).

## Decision

| Topic | Decision |
|---|---|
| Original code | `MIT OR Apache-2.0` |
| Documentation, including the planning pack | `CC-BY-4.0` |
| Machine-readable licensing | REUSE 3.x with `REUSE.toml`; `reuse lint` runs in CI |
| Origin of contributions | Developer Certificate of Origin 1.1: every commit is signed off (`git commit -s`) |
| Third-party code | Keeps its own licence and is listed in `THIRD_PARTY_NOTICES.md` |
| Rust dependencies | Permissive licences only, listed in `LICENSING.md`, enforced by cargo-deny |
| AI-generated contributions | Disclosed in the pull request and in a `Co-Authored-By` trailer; a human signs off and is accountable |
| Clean-room work | Governed by `CLEAN_ROOM.md`: no leaked or decompiled code, a source ledger |

Policy details live in [LICENSING.md](../../LICENSING.md),
[THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md),
[CLEAN_ROOM.md](../../CLEAN_ROOM.md) and [AI_POLICY.md](../../AI_POLICY.md).

## Consequences

- Users and distributors may choose MIT or Apache-2.0 for the project's own code;
  documentation may be reused with attribution.
- A sign-off certifies origin and rights; it does **not** settle AI copyright or
  licensing questions. Uncertain cases wait for review rather than being merged.
- System components with GPL and LGPL licences (Linux kernel, Wine, Darling) are
  distributed as separate packages with their notices. Whether they are legally
  separate works from the Rust crates is not asserted; architecture boundaries do
  not settle that question.
- **Open:** the direction has not been reviewed by a lawyer. Expert review is
  sought before broader distribution, together with trademark and artwork
  questions ([docs/06](../06-repository.md)).

## Evidence

- [docs/06-repository.md](../06-repository.md) ("License and provenance"),
  [docs/03-ai-engineering.md](../03-ai-engineering.md), [docs/09-sources.md](../09-sources.md)
- `LICENSE-MIT`, `LICENSE-APACHE`, `LICENSES/`, `REUSE.toml`, `deny.toml` in this repository
