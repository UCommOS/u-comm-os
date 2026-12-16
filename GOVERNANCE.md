# Governance

UCommOS is owner-led today and is designed to become community-driven. Authority
is limited on purpose: [AI_POLICY.md](AI_POLICY.md) states what automation may
never do. The reasoning behind these rules is in
[docs/03-ai-engineering.md](docs/03-ai-engineering.md) and
[docs/06-repository.md](docs/06-repository.md).

## 1. Roles

| Role | Decides and does | Never |
|---|---|---|
| **Owner** | Product direction, risk policy, permissions, budgets, release promotion, major architecture decisions, risk exceptions | Silent exceptions; unrecorded decisions |
| **Maintainer** | Owns components; reviews and approves changes; triages the backlog | Approves their own pull request |
| **Reviewer** | Evaluates a diff independently: findings with path, line, severity and rationale | Executes untrusted pull-request code with credentials; approves their own work |
| **Contributor** (human or AI-assisted) | Proposes and implements changes under these rules | Writes to protected branches; uses privileged tokens; changes acceptance criteria unilaterally |

The organisation currently has one member, who is owner and maintainer at once.
That is why section 4 exists.

## 2. How decisions are made

- **Product requirements** come from the owner: the Omarchy base, the two initial
  host architectures, AI-assisted development with community collaboration, and
  the compatibility roadmap ([MASTER_PLAN.md](MASTER_PLAN.md)).
- **Engineering decisions** are recorded as architecture decision records in
  [docs/adr](docs/adr/README.md): context, alternatives, decision, consequences,
  evidence, owner and date. An ADR is *Proposed* until the owner accepts it, and
  it is superseded only by a newer ADR.
- **The backlog is the plan of record.** A change to scope or to the dependency
  graph is a pull request on the seed in `docs/backlog/`, re-imported with
  `scripts/github`. GitHub Issues are the live ledger.
- **Status follows events.** An issue is Done only with evidence and a merged
  change or an accepted research report ([docs/08](docs/08-github-project.md)).
  Blockers stay visible; nothing is marked Done on mock results.
- **Policy is risk class R2.** Changes to this file, [AI_POLICY.md](AI_POLICY.md),
  [SECURITY.md](SECURITY.md), [CLEAN_ROOM.md](CLEAN_ROOM.md),
  [LICENSING.md](LICENSING.md), [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md),
  `REUSE.toml`, `deny.toml`, `.github/CODEOWNERS`, the CI workflows and the
  rulesets go through a protected pull request and are recorded in an ADR.

## 3. Review and merge

- Every change lands through a pull request with the required checks green on its
  head commit.
- The author never approves their own work, whether human or AI. A separate
  reviewer evaluates every diff; AI findings are advisory.
- Risk classes follow [docs/03](docs/03-ai-engineering.md):

  | Class | Examples | Gate |
  |---|---|---|
  | R0 | documentation only, non-policy typos | checks, independent review, one human approval |
  | R1 | ordinary safe logic, isolated tests, non-privileged adapters | checks on both host ISAs, independent review, one human approval |
  | R2 | boot, install and update, `unsafe`/FFI, security, parser and sandbox boundaries, dependencies, licensing, build and release, CI and merge policy | R1 gates, expanded tests, and either two independent human approvals or an exception under section 4 |

- A reviewer may raise a class. An author, human or AI, may not lower it.
- Merging is squash-only. Automatic merging and a merge queue stay off until the
  policy that gates them has been proven (story `S02.02.03`).

## 4. One maintainer

With a single member, the "two independent human approvals" gate would block
every R2 change. The rule:

> An R2 change waits until a second trusted reviewer exists, **or** the owner
> records an explicit, narrowly scoped exception in an issue before the work
> starts: what it covers, why it is needed, which compensating controls apply,
> and when it expires.

An exception never lowers a risk class. It is never granted by a bot or by a
second automated identity. It is not a precedent: each exception names the
stories it covers and ends when they are accepted or rejected.

With one member the owner is also the author of record of agent-assisted work.
The owner may then merge a pull request after the checks are green and the
independent review's findings are answered, and says so in the pull request. An
agent merges only on that explicit instruction and never on its own authority.

## 5. Ownership of sensitive paths

[.github/CODEOWNERS](.github/CODEOWNERS) names the owner of `.github/`,
`docs/operations/`, `scripts/`, the policy documents and the licence and
dependency files. While there is one owner the entry is informative: it documents
ownership and becomes a required review as soon as a second owner exists.

## 6. Succession

Succession is **not arranged yet**: the organisation has one member and no
second owner. Before the first external maintainer joins, the owner will add a
second organisation owner, record in this file who may approve R2 changes and
promote releases, and enforce two-factor authentication for the organisation.
Until then the escalation path is an issue addressed to `@desmondc9`.
