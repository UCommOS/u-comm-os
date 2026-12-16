# UCommOS — Master execution plan

**Revision:** 1.1 · 2026-12-16 · Foundation in progress; no images, nothing supported yet  
**History:** 1.0 · 2026-12-11 · Planning baseline, not implemented software

Repository: [UCommOS/u-comm-os](https://github.com/UCommOS/u-comm-os)  
Project: [UCommOS Project #1](https://github.com/orgs/UCommOS/projects/1/views/1)  
Local checkout: `~/Repos/desmondc9-u-comm-os/`

## 1. Mission and immediate priorities

Build a community-driven, Linux-kernel-based operating system on **DHH's Omarchy**, with a unified application experience across operating systems and CPU architectures. Rust-first, not Rust-only; reuse upstream projects rather than rewriting them. Initial host architectures are **x86_64 and aarch64 (ARM64) only**. No RISC-V or other host architectures in the initial roadmap.

The first release is successful only when BOTH tracks deliver:

1. **Platform:** a version-pinned Omarchy-derived UCommOS boots and reaches a usable graphical session on both architectures, with documented supported reference devices, install/update/recovery tests, and downloadable verified images.
2. **Engineering:** humans and AI can continuously turn issues into reviewed PRs, execute native dual-architecture CI, review risk and provenance, merge eligible PRs automatically via protected GitHub mechanisms, and convert verified failures into next tasks. The feedback loop must be demonstrated, not just described.

Windows and macOS compatibility are the next product differentiator. Bidirectional cross-ISA execution is a first-class design requirement, but not a boot-release prerequisite. Android and iOS enter the same future milestone as independent parallel tracks; OpenHarmony/HarmonyOS follows. No claim of universal compatibility, DRM bypass, or support for every device.

## 2. Reading and execution index

| Order | Document | Purpose |
|---|---|---|
| 1 | [Vision & architecture](docs/01-architecture.md) | Product boundaries, runtime architecture and support matrix |
| 2 | [Omarchy base & dual-architecture delivery](docs/02-platform.md) | Baseline lock, image build, hardware validation, update and recovery |
| 3 | [AI engineering and iteration](docs/03-ai-engineering.md) | Agent roles, autonomy, feedback loop, review and merge policy |
| 4 | [Security, CI and toolchain](docs/04-quality-security.md) | Workflow trust, required checks, free/open tools, release controls |
| 5 | [Roadmap and parallel execution](docs/05-roadmap.md) | Milestone gates, dependency graph, execution waves |
| 6 | [Repository structure and governance](docs/06-repository.md) | Layout, ownership, licenses and ADR policy |
| 7 | [Compatibility and testing](docs/07-compatibility.md) | Windows/macOS, cross-ISA, Android+iOS, HarmonyOS |
| 8 | [GitHub Project operations](docs/08-github-project.md) | Epic/feature/story import, statuses, fields and sync |
| 9 | [Agile backlog](docs/backlog/README.md) | Canonical epics, features and executable stories |
| 10 | [Machine-readable backlog](docs/backlog/backlog.json) | Stable IDs, dependencies, acceptance criteria for agents/import |
| 11 | [Initial ADR register](docs/adr/README.md) | Accepted direction vs pending engineering decisions |
| 12 | [Sources & assumptions](docs/09-sources.md) | Verified upstream references, limits, revalidation requirements |
| 13 | [Agent entry point](AGENTS.md) | Persistent rules for humans and coding agents |

## 3. First invocation (copy into your coding agent)

> Read MASTER_PLAN.md and AGENTS.md completely, then follow the linked documents in order. Inspect the local checkout, remote, issues, project fields and actual permissions. Treat backlog.json as the planned canonical seed; reconcile it with existing issues rather than duplicating work. Execute M0 only at first: establish the reviewable repository foundation, validate permissions, create/sync backlog and prepare minimal CI. Submit a bootstrap PR, or obtain explicit owner approval for the first commit if the repository is empty. Do not start M1 until the M0 gate is accepted. Then execute the platform and AI-engineering tracks in parallel using isolated worktrees and ready stories whose dependencies have been verified. Report file paths, issue URLs, PRs, actual checks, artifacts, blockers, and next ready stories. Never fabricate progress or bypass approvals.

## 4. Decision and execution protocol

- Owner-approved product requirements: Omarchy base, two initial host ISAs, AI development + community collaboration, Windows/macOS compatibility, cross-ISA, Android+iOS in same future phase.
- Design proposals in this pack (tool choices, reference hardware, automatic merge thresholds, license defaults) require owner/maintainer validation before use. Record ADRs; preserve upstream licenses and constraints.
- GitHub issues are the live work ledger; the seed backlog is versioned. Changes to scope/dependency graph go through a PR. An issue is Done only with evidence and a merged change or accepted research report.
- No destructive operations on developer machines, direct pushes to protected branches, force pushes, unauthorized credentials, public disclosure of vulnerabilities, or unbounded AI jobs.
- Do not implement every future subsystem during bootstrap. First deliver the two explicit objectives and their gates.

## 5. Status

Revision 1.0 described the pre-execution state: a planning package with nothing built. This revision records the state observed in the repository on 2026-12-16.

| Area | State |
|---|---|
| Repository | `UCommOS/u-comm-os` starts from an owner-approved root commit on `main`; every further change lands through a reviewed pull request |
| Planning pack | Imported unchanged; per-file checksums in [SEED_SHA256SUMS](docs/SEED_SHA256SUMS) |
| M0 foundation | In progress under the [M0 spec](plans/2026-12-11-1544-m0-foundation/spec.md): policy set, starter Rust workspace, backlog importer, minimal CI |
| Images, boot tests, compatibility | None. No image has been built, no device booted, no compatibility claim verified |
| Milestones | M0 not yet accepted; M1 and later not started |

GitHub Issues and Project #1 are the live work ledger; an issue is Done only with evidence and a merged change or an accepted research report ([docs/08](docs/08-github-project.md)). Verify external versions and permissions before relying on them; sources and their verification dates are in [docs/09](docs/09-sources.md).
