# 04 — CI, security and open-source tooling

[Master index](../MASTER_PLAN.md)

## Recommended tooling (verify current eligibility before enabling)

| Area | Default tool | Cost / notes |
|---|---|---|
| Repository and backlog | GitHub Issues, Projects, sub-issues, Actions, CODEOWNERS, rulesets | Public organization repository supports rulesets and merge queue; confirm org permissions |
| Native CI | `ubuntu-24.04` and `ubuntu-24.04-arm` standard runners | Standard hosted runners free for public repos, subject to availability and limits; actual Omarchy testing in target environment, not Ubuntu alone |
| Rust | rustfmt, Clippy, cargo test --locked, cargo-deny, cargo-nextest (optional), cargo-llvm-cov | Open tools; Miri/fuzz on suitable nightly/platform; no universal coverage claim |
| Shell and packaging | ShellCheck, shfmt, actionlint, bats-core | Open tools; test installers only in disposable VMs |
| Security | CodeQL for supported languages (including Rust), Dependabot, dependency review, zizmor, OpenSSF Scorecard | Public repo features and open tools; confirm exact feature eligibility and rules |
| License and supply chain | REUSE/SPDX, ScanCode, Syft, DCO, signed checksums / attestations | Open tools; pin versions, review findings; SBOM per image |
| Review annotations | reviewdog (optional) | Open source; deterministic lint feedback, not an AI reviewer |
| AI review | provider-neutral read-only reviewer; candidate GitHub Agentic Workflows or Gemini CLI action | AI inference not necessarily free; compare actual quotas, data terms and security; Copilot review not assumed free |
| Release | GitHub Releases, reproducible source inputs, provenance attestations (where supported), external storage if necessary | Never sign from untrusted jobs; verify asset limits |

Start with minimal tools (format, lint, tests, DCO, REUSE, cargo-deny, actionlint/zizmor, CodeQL as applicable); avoid redundant bots. Evaluate external GitHub Apps for permission scope, maintenance and cost, with explicit owner approval. No required paid service for baseline contributor CI.

## Required check contract

Stable unique names: `policy`, `format-lint`, `test-x86_64`, `test-aarch64`, `license-security`, `integration`, `review-gate`. A trusted aggregator `required-gate` validates expected check results and applicability on exact head/merge-group SHA; missing, cancelled, unexpected skipped or stale checks fail. Path filters must not leave mandatory checks pending or incorrectly green. Initially run both native Rust CI jobs for all code changes. Risk-aware image/boot tests required on platform-affecting changes; nightly full matrix. Use CI fixtures and report `not-applicable` distinctly with justification. Confirm required check names exist before enabling rulesets; bootstrap in staged order to avoid deadlock.

Configure protected main: no direct pushes/force/delete; required PR, required approvals, dismiss stale approvals, require approval of latest reviewable push by other than pusher where available, resolve conversations, required CODEOWNERS review for sensitive paths, required checks and merge queue when available; squash merge preferred. Restrict bypass permissions and audit admin actions. Merge queue workflows must include `merge_group`; avoid concurrency cancellation of unrelated merge-group runs. Use native auto-merge or queue only, not a bot with a blanket admin token. Maintain policy docs and CODEOWNERS, protect `.github/`, AGENTS and release/build policy files.

## Trust separation

Untrusted PR build: ephemeral hosted runner, least privilege, no secrets, no writable shared cache that trusted jobs consume blindly, no production devices. Use separate trusted workflows for release, project sync, AI comments/checks; no `pull_request_target` checkout of PR head, no `workflow_run` artifact execution from untrusted jobs, no shell interpolation of event data. Parse all external strings as data; pin actions to full commit SHA; audit action source and dependencies. Prefer short-lived scoped GitHub App installation tokens for cross-repo/project actions (owner approves installation); do not store broad PATs. Protect OIDC audiences, environment approval and signing keys. Sensitive reference Windows/macOS/physical-device runners must not accept arbitrary fork code; run approved exact SHA in isolated lab with no credentials in guest.

## Release gate

Per target profile: build from reviewed main commit and pinned sources; verify image checksum, SBOM, package signatures, provenance, boot/install/reboot/GUI/network and rollback evidence. Sign/promote in isolated trusted job after maintainer approval. Publish supported hardware, known limitations and recovery instructions. Never expose private signing keys or claims of certification. If security scan detects vulnerability, use private security reporting and coordinated disclosure.
