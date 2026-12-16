# 09 — Sources, evidence and assumptions

[Master index](../MASTER_PLAN.md)

Research date 2026-12-11. These are primary references used for design, not a claim that any tool was installed or tested. Revalidate current tag, terms, policies and exact feature availability before execution.

| Reference | Relevance |
|---|---|
| [DHH Omarchy 4.6 announcement, Dec 2 2026](https://omarchy.org/news/2026/12/omarchy-4-6/) | official x86/ARM/Snapdragon images and named ARM hardware; actual support varies by profile |
| [Omarchy source](https://github.com/omacom/omarchy), [releases](https://github.com/omacom/omarchy/releases), [hardware manual](https://omarchy.org/manual/omarchy-on/) | upstream MIT description, release and device baseline; inspect exact tag |
| [Omarchy AGENTS.md](https://github.com/omacom/omarchy/blob/quattro/AGENTS.md), [update process](https://github.com/omacom/omarchy/blob/quattro/docs/update-process.md) | architecture-specific packages and update channels; use pinned version |
| [GitHub Actions billing](https://docs.github.com/en/actions/concepts/billing-and-usage), [workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax) | free standard public repo runners; native ARM labels and constraints |
| [Rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets), [merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue) | public org repo protection and `merge_group` integration |
| [Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use), [pull_request_target security](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target) | fork/secret separation and action SHA pinning |
| [CodeQL](https://docs.github.com/en/code-security/concepts/code-scanning/codeql/codeql-code-scanning), [security feature availability](https://docs.github.com/en/code-security/getting-started/github-security-features) | public repo scanning and language coverage |
| [GitHub Agentic Workflows](https://docs.github.com/en/actions/tutorials/develop-agentic-workflows-in-github-actions), [Gemini CLI action](https://github.com/google-github-actions/run-gemini-cli), [Copilot review](https://docs.github.com/en/copilot/concepts/agent-capabilities/agent-powered-workflows-and-operations/code-review) | candidate AI review/orchestration, not guaranteed free inference |
| [Wine](https://www.winehq.org/), [Wine tests](https://github.com/wine-mirror/wine/tree/master/dlls), [Clean Room](https://gitlab.winehq.org/wine/wine/-/wikis/Clean-Room-Guidelines), [Proton](https://github.com/ValveSoftware/Proton) | Windows runtime and upstream policy; recheck current rules |
| [Darling](https://github.com/darlinghq/darling), [FEX](https://github.com/FEX-Emu/FEX), [Box64](https://github.com/ptitseb/box64), [QEMU user](https://www.qemu.org/docs/master/user/main.html) | runtime and translator candidates; combinations need direct tests |
| [Waydroid](https://github.com/waydroid/waydroid), [touchHLE](https://github.com/touchHLE/touchHLE), [Darling iOS discussion](https://github.com/darlinghq/darling/issues/1416) | Android container and early iOS HLE research, not modern iOS app support |
| [OpenHarmony](https://github.com/openharmony), [ACTS](https://github.com/openharmony/xts_acts) | future open-system feasibility |
| [REUSE](https://reuse.software/), [DCO](https://developercertificate.org/), [cargo-deny](https://github.com/EmbarkStudios/cargo-deny), [zizmor](https://github.com/zizmorcore/zizmor), [actionlint](https://github.com/rhysd/actionlint), [Scorecard](https://github.com/ossf/scorecard), [Syft](https://github.com/anchore/syft) | open tooling candidates |

Assumptions requiring owner validation: available ARM hardware and x86 test PC; image builder storage/runner capacity; budget/model provider; contributor reviewer availability; exact license and trademark obligations; GitHub write and project scopes. No physical tests, upstream patches or GitHub changes made here. No current claims for untested compatibility combinations. Use English docs/issues for international contributors; change via governance if preferred.
