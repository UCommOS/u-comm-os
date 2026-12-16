# Contributing to UCommOS

UCommOS is pre-alpha: nothing is supported yet, and the backlog, not enthusiasm,
decides what gets built ([MASTER_PLAN.md](MASTER_PLAN.md)). This page is the short
path from "I want to help" to a merged pull request. The rules behind it are in
[GOVERNANCE.md](GOVERNANCE.md), [AI_POLICY.md](AI_POLICY.md),
[LICENSING.md](LICENSING.md) and [docs/03-ai-engineering.md](docs/03-ai-engineering.md).

## 1. Find work

- GitHub Issues are the live ledger. Every issue is an Epic, a Feature or a Story
  with a stable ID in its title (`[S01.01.01] …`) and its acceptance criteria in
  the body.
- Pick **one** Story whose status is *Ready* (its dependencies are Done with
  evidence) and that nobody is assigned to. The files under `docs/backlog/` are
  the plan of record, not the queue: do not start work from them directly.
- A bug, a regression or an idea becomes a *new proposed issue*. Do not widen the
  scope of an existing Story.

## 2. Branch and work

- One Story, one branch, one pull request, cut from a fresh `main`:
  `feature/<story-id>-<topic>` or `fix/<topic>`.
- Use your own worktree or clone. Never share build output or runtime prefixes
  with another contributor or agent.
- Implement the minimal scope. Use safe Rust: `unsafe_code = "deny"` holds for
  the whole workspace, and `unsafe` or FFI needs an accepted ADR that justifies
  it and defines ownership and failure behaviour.
- Do not add a dependency without a reviewed decision. Its licence must be on the
  allow-list in [LICENSING.md](LICENSING.md); anything else needs an ADR first.
- Use an upstream project's own build system and policy. Never rewrite upstream
  code only to change its language.

## 3. Test first, and say what you did not test

- Turn the Story's acceptance criteria into unit tests before you write the
  implementation. Every change ships with its tests.
- Run what applies to your change, and run it on the exact commit you push:

  ```sh
  cargo fmt --all -- --check
  cargo clippy --locked --all-targets -- -D warnings
  cargo test --locked --all-targets
  sh scripts/ci/tool_tests.sh
  python3 scripts/ci/check_links.py .
  ```

- A failing test is fixed at its root. It is never made to pass by skipping a
  case, loosening an assertion, changing a gate or returning a fake success.
- Report failures as they are. List the tests you did **not** run and why,
  together with the architecture you ran on.

## 4. Commit

- Small commits, one logical change each. Subject in Conventional Commits form
  (`feat:`, `fix:`, `docs:`, `ci:`, `chore:`), imperative, at most 72 characters.
- Sign off every commit (Developer Certificate of Origin 1.1) with `git commit -s`.
  Your `Signed-off-by` must carry the same identity as the commit author.
- Pull requests are squash-merged; the pull request title becomes the commit
  subject, so write it like a commit subject.
- **Dependabot pull requests.** Dependabot's commits carry no sign-off, and the DCO
  check makes no exception for automated authors. A maintainer who takes
  responsibility for the update signs it off under their own identity before the
  merge: check out the Dependabot branch, run `git commit --amend --reset-author
  --signoff`, push it, and wait for the checks to run again — or replace the pull
  request with a signed-off one of your own.

## 5. Open the pull request

- Fill in the [template](.github/pull_request_template.md): the Story ID and
  issue (`Closes #n`), summary, affected components, architectures tested, the
  risk class recorded in the backlog, evidence (commands, results, head SHA),
  tests run and not run, licences and provenance, AI tool and model usage, the
  human accountable contributor, the performance-gate statement and the
  documentation checklist.
- The checks `policy`, `format-lint`, `test-x86_64`, `test-aarch64` and
  `license-security` must pass on the head commit of the pull request.
- Never approve your own pull request, and never approve or merge your own work
  through a second automated identity. A separate reviewer evaluates every diff
  ([GOVERNANCE.md](GOVERNANCE.md)).
- After the merge, confirm that the post-merge checks pass. A Story is closed by
  a human, with evidence, from real events only.

## 6. If you contribute with an AI assistant

[AI_POLICY.md](AI_POLICY.md) applies in addition to everything above:

- Disclose the tool and model in the pull request and in a `Co-Authored-By`
  trailer on each commit.
- You are the author. You are accountable for every line, including generated
  ones, and you sign off the commit yourself.
- Never let a tool approve, merge, grant permissions or change rulesets.
