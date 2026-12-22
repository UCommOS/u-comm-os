# M0 inspection record — raw evidence

Task `2026-12-11-1544-m0-foundation` · Story **S00.01.01** (Inspect repository and approve scope) · Risk R2
Recorded 2026-12-11 (UTC+8). Companion of [spec.md](spec.md).

Everything below was produced by **read-only** commands. In this step nothing was committed, pushed,
created or changed on GitHub, and no repository was initialised locally (see §12).

Sections 1–12 are the record of 2026-12-11. **§13 (re-inspection) and §14 (actions taken) describe
2026-12-16** and are current where they differ.

## 1. Local checkout

| Item | Observed |
|---|---|
| Expected checkout | `MASTER_PLAN.md` names `~/Repos/desmondc0-u-comm-os/`; the directory that exists is `~/Repos/desmondc9-u-comm-os/` (created 2026-12-11 09:10, owner `desmond`, mode 755) |
| Content | **Empty** (`ls -la` shows only `.` and `..`) |
| Git state | **Not a git repository.** Any `git` command run inside it resolves to an ancestor repository (the `$HOME` repository), whose remote is a different project. Hazard: a careless `git add`/`git commit` there would land in the wrong repository. |
| Ignored by the ancestor repository | Yes — `git check-ignore -v` matches `.gitignore:17:/*`, so files placed here do not dirty the ancestor repository |
| Existing worktrees for this project | None under `~/Repos/worktrees/` |
| Repo shape (once initialised) | Will be **Shape A** (single repository, no submodules, no subtrees) |

## 2. Planning pack (source of the seed)

Location: a directory outside the repository on the developer workstation; 30 files.

| Property | Observed |
|---|---|
| Files | `MASTER_PLAN.md`, `AGENTS.md`, `docs/01-…09-*.md` (9), `docs/adr/README.md`, `docs/backlog/{README.md,E00…E15.md,backlog.json}` (18) |
| Encoding | UTF-8 (2 files are pure ASCII: `docs/adr/README.md`, `backlog.json`), LF line endings (0 CR bytes in any file), no BOM |
| `docs/backlog/backlog.json` | 107,815 bytes, sha256 `ff7cfa38cbaf68fbebffdad9ebeecf5846a4943e946696eea13b04e2a43afebc` |
| Per-file sha256 | `sha256sum` of the 30 files, digest of the list `0a5f0b4e1414289ae1bbcddc84faf1dff3e7db2c71d9f7fe5d88dc6f61a5e005`; full list to be stored as `docs/SEED_SHA256SUMS` by the bootstrap PR |
| Internal links | 78 relative links checked, 0 broken |

## 3. Backlog seed validation (dry-run, offline)

A one-off structural validator (no network) was run against `backlog.json` and the `E*.md` epic files:

```text
OK dependency_waves: 34 declared waves == computed
OK gate M0 = S00.02.04; transitive deps=5; covers 6/6 stories of M0
OK gate M1 = S04.01.02; transitive deps=28; covers 23/23 stories of M1
OK gate M2 = S07.01.03; transitive deps=40; covers 12/13 stories of M2
OK gate M3 = S08.03.03; transitive deps=49; covers 9/9 stories of M3
OK gate M4 = S11.01.03; transitive deps=58; covers 9/9 stories of M4
OK gate M5 = S14.02.01; transitive deps=65; covers 7/7 stories of M5
OK markdown cross-check: 70 stories, 32 features, 16 epics compared
epics=16 features=32 stories=70 waves=34
WARNINGS: none
ERRORS: none
exit=0
```

Checks performed: ID uniqueness and format (`E\d\d`, `F\d\d.\d\d`, `S\d\d.\d\d.\d\d`), every parent and
dependency reference resolves, no self-dependency, graph is acyclic (Kahn), declared `dependency_waves`
equal the recomputed topological waves, milestone gates point at existing stories, epic/feature/story
titles are identical in JSON and in the Markdown epic files, required enumerations (`risk`, `priority`,
`required`/`research` booleans) are well formed.

Derived counts used by the import plan:

| Quantity | Value |
|---|---|
| Nodes to create | **118** = 16 epics + 32 features + 70 stories |
| Parent links (sub-issues) | 102 = 32 (feature → epic) + 70 (story → feature) |
| Dependency edges (`blocked_by`) | 117 |
| Distinct areas | 16 |
| Research stories / optional stories | 12 / 1 (`S06.01.02`, the only story not covered by the M2 gate — consistent with "optional experiments do not block") |
| Stories per milestone | M0:6 M1:23 M2:13 M3:9 M4:9 M5:7 M6:3 |
| M0 risk mix | 5 × R2, 1 × R1 (`S00.02.01`) — all required |

Existing issues to reconcile against: **0** (repository has no issues). Dry-run outcome: 118 creates,
0 updates, 0 ambiguous matches.

## 4. Developer workstation toolchain

| Tool | Version / state |
|---|---|
| Platform | WSL2 Ubuntu 26.04, x86_64, 20 vCPU, 47 GiB RAM, ≈780 GiB free; `/dev/kvm` present |
| git | 2.53.0; `user.name`/`user.email` set; `init.defaultBranch=main`; no commit signing configured |
| gh | 2.106.1; authenticated as `desmondc9`; git protocol **SSH** (SSH test: `Hi desmondc9! You've successfully authenticated`) |
| Rust | rustup 1.29.1; stable **1.99.1** (rustc/cargo 1.99.1); installed target `x86_64-unknown-linux-gnu` only |
| Python / uv | 3.14.4 / 0.12.17 |
| podman | 5.7.0 |
| Present | jq, gitleaks, node/npm, codex, claude, opencode CLIs |
| Missing (installable or supplied by CI) | reuse, shellcheck, shfmt, actionlint, zizmor, cargo-deny, cargo-nextest, syft, QEMU, cosign |

No ARM64 execution capability exists on the workstation: the aarch64 half of the dual-ISA evidence must
come from the native `ubuntu-24.04-arm` GitHub-hosted runner (verified label, §9).

## 5. GitHub authentication and permissions

```text
gh auth status → Logged in to github.com account desmondc9 — Active account: true
Token scopes: 'admin:public_key', 'gist', 'read:org', 'repo', 'workflow', 'write:packages'
```

| Capability | Result |
|---|---|
| Repository administration (`admin`, `maintain`, `push`, `pull`) | **true** on `UCommOS/u-comm-os` |
| Create issues, labels, milestones, rulesets; edit repository settings | Allowed by `repo` + admin role |
| Read or write GitHub **Project #1** (`gh project …`, GraphQL `projectV2`) | **Blocked** — `INSUFFICIENT_SCOPES`: the `projectV2` field requires `read:project` |
| List organisation rulesets | Blocked — needs `admin:org` |

Only the owner can grant the missing scope (interactive `gh auth refresh`); the agent must not expand
its own token scopes.

## 6. Organisation `UCommOS`

```json
{"login":"UCommOS","plan":"free","public_repos":1,"total_private_repos":0,
 "default_repository_permission":"read","two_factor_requirement_enabled":false,
 "web_commit_signoff_required":false}
members: desmondc9 → {"role":"admin","state":"active"}
```

One member, who is also the organisation administrator. There is no second maintainer.

## 7. Repository `UCommOS/u-comm-os`

```text
id 1491026135 · PUBLIC · created 2026-12-10T08:37:30Z · isEmpty: true · size: 0
branches 0 · tags 0 · releases 0 · pull requests 0 · issues 0 · milestones 0 · rulesets []
default branch name configured: main (unborn)
issues: on · projects: on · wiki: on · discussions: off
merge methods allowed: merge commit, squash, rebase · deleteBranchOnMerge: false
dependabot security updates: disabled · secret scanning / push protection: disabled
license: none · labels: GitHub defaults only
```

## 8. Project `UCommOS` Project #1

`https://github.com/orgs/UCommOS/projects/1` — **could not be read** (§5). Existence is taken from
`MASTER_PLAN.md`; its fields, views, existing items and workflows are unknown until the owner grants
`project` scope. The import plan therefore treats the Project mapping as "discover, then map — never
invent duplicate fields".

## 9. External facts revalidated (GitHub Docs, fetched 2026-12-11)

| Fact | Source | Relevance |
|---|---|---|
| Rulesets are available in public repositories with GitHub Free / GitHub Free for organizations | `…/managing-rulesets/about-rulesets` | M0 protected `main` is possible on this plan |
| Pull request merge queues are available in any public repository owned by an organization | `…/managing-a-merge-queue` | M1 `S02.02.03` is possible on this plan |
| Standard hosted runners for public repositories include arm64 Linux labels `ubuntu-24.04-arm`, `ubuntu-22.04-arm`, `ubuntu-26.04-arm` (4 vCPU, 16 GB RAM, 14 GB SSD) and x64 `ubuntu-24.04` | `…/runners/github-hosted-runners` | Native `test-aarch64` job label exists |
| CodeQL supported languages include Rust, Swift and GitHub Actions workflows | `…/about-code-scanning-with-codeql` | `S03.01.02` premise holds (to confirm for the repo at M1) |
| REST primary limit 5,000 requests/hour per authenticated user (shared across PAT/OAuth/App user tokens); secondary limits: ≤100 concurrent requests, ≤900 points/min REST, ≤2,000 points/min GraphQL, **≤80 content-generating requests/minute and ≤500/hour**; points: GET 1, GraphQL query 1, GraphQL mutation 5, REST write 5; honour `retry-after` / `x-ratelimit-reset`, otherwise wait ≥60 s with exponential backoff | `…/rate-limits-for-the-rest-api` | Sizes and paces the backlog import (spec §9) |
| Sub-issues REST API: `POST /repos/{owner}/{repo}/issues/{n}/sub_issues` with `sub_issue_id` (issue **id**, not number); "creating content too quickly … may result in secondary rate limiting"; API version header `2026-03-10` | `…/rest/issues/sub-issues` | Epic → Feature → Story hierarchy |
| Issue dependencies REST API: `POST /repos/{owner}/{repo}/issues/{n}/dependencies/blocked_by` with `issue_id` | `…/rest/issues/issue-dependencies` | Dependency graph as native links |

Not verifiable from documentation in this step: whether organisation **issue types** are enabled here
(fallback: `type:*` labels), whether Project **views** can be created through the API (fallback: documented
manual steps), and GitHub's documented issue title/body size limits (the import tool will enforce
conservative limits and surface API errors).

## 10. Upstream indicator (not a baseline lock)

`omacom/omarchy`: license MIT, default branch `quattro`, not archived. Releases: `v4.6.1`
(2026-12-10, stable), `v4.6.0` "Omarchy 4.6.0" (2026-12-05), preceded by `v4.6.0-rc1/rc2`. GitHub
releases carry **0 attached assets** (installer images are distributed elsewhere). This is an indicator
only: selecting, checksumming and locking the exact release is story `S01.01.01` (M1).

## 11. Anomalies and hazards found

| # | Finding | Consequence |
|---|---|---|
| A1 | Repository is empty: no base branch exists, so no pull request can be opened yet | The first commit on `main` needs explicit owner approval (`MASTER_PLAN.md` §3) |
| A2 | Token lacks `project` scope | Project cannot be read or written; `S00.02.02` cannot be fully verified until the owner refreshes the scope |
| A3 | Single maintainer, but 5 of 6 M0 stories are R2 | `docs/03-ai-engineering.md`: R2 stays blocked "until a second trusted reviewer exists or owner records an explicit narrowly scoped exception in an issue; no bot substitute" |
| A4 | An author cannot approve their own pull request | A ruleset with "required approvals" would deadlock the only maintainer; approvals must stay at 0 until a second human or a separate agent identity exists |
| A5 | `MASTER_PLAN.md` names `desmondc0-u-comm-os`, the real directory is `desmondc9-u-comm-os` | Fix the path in the bootstrap PR |
| A6 | `MASTER_PLAN.md` §5 describes the pre-execution state | Must be updated through the bootstrap PR once real state exists |
| A7 | Commit identity e-mail will be public in a public repository | Owner decision (D7) |
| A8 | Wiki enabled, discussions disabled, all three merge methods allowed, Dependabot/secret scanning off, auto-merge default | Repository-setting changes proposed in Phase 6, each owner-approved |
| A9 | Intermittent `TLS handshake timeout` from the workstation to `api.github.com` (≈2 of ≈25 calls) | Import tool and scripts need timeouts + retries; a working egress proxy exists |
| A10 | GitHub Free organisations do not expose an organisation audit log | Compensating control: every ruleset/setting change is versioned in-repo and approved in an issue |
| A11 | Existing `gh` convention in the owner's repositories: `Co-Authored-By: <Model> <…>` trailers | AI usage is disclosed with the same kind of trailer (D7) |

## 12. Actions taken in this step

| Kind | Detail |
|---|---|
| GitHub writes | **None** |
| Local repository mutations | **None** (no `git init`, no commit, no push, no branch) |
| Files written | This task directory only: `plans/2026-12-11-1544-m0-foundation/{spec.md,inspection-record.md,implementation-phase-*.md}` |
| Scratch (not in the repository) | One-off validator script and the seed checksum list under the session scratch directory |
| Token / permission changes | **None** |

## 13. Re-inspection on 2026-12-16 (08:58–09:40 CST, before Checkpoint A)

Read-only unless stated. Sections 1–12 above describe 2026-12-11; where this section differs, this section
is current.

### 13.1 Local checkout (supersedes §1)

| Item | Observed |
|---|---|
| Git state | Now **is** a git repository: `.git` created 2026-12-16 08:47:15 CST (before this session started), unborn branch `main`, no commits, no remote |
| `git rev-parse --show-toplevel` | `/home/desmond/Repos/desmondc9-u-comm-os` — commands resolve to this repository, not to the ancestor |
| Ignored by the ancestor repository | Still yes (`.gitignore:17:/*`) |
| Action taken | `git remote add origin git@github.com:UCommOS/u-comm-os.git` (SSH; `ssh -T git@github.com` → `Hi desmondc9! You've successfully authenticated`) |

### 13.2 Planning pack

| Property | Observed |
|---|---|
| Files | 30; 0 CR bytes in any file; no UTF-8 BOM; newest mtime 2026-12-11 10:26:08 (before the first inspection) |
| Per-file comparison | The 2026-12-11 sha256 list (30 lines, recovered from that session's shell-output archive) was compared file by file: **30 identical, 0 mismatched**, no file only in the list or only on disk |
| `backlog.json` | sha256 `ff7cfa38cbaf68fbebffdad9ebeecf5846a4943e946696eea13b04e2a43afebc` (unchanged) |

### 13.3 GitHub (live at 09:05 CST, all read-only)

```text
repo UCommOS/u-comm-os: PUBLIC · size 0 · default_branch main · created 2026-12-10T08:37:30Z
branches 0 · git ls-remote (HTTPS and SSH): no refs · issues 0 · pull requests 0 · milestones 0
labels: the 10 GitHub defaults · permissions: admin, maintain, push, pull = true
allow_merge_commit true · allow_squash_merge true · allow_rebase_merge true · allow_auto_merge false
squash_merge_commit_message COMMIT_MESSAGES · squash_merge_commit_title COMMIT_OR_PR_TITLE
delete_branch_on_merge false · has_wiki true · has_discussions false
dependabot_security_updates disabled · secret_scanning disabled · secret_scanning_push_protection disabled
org UCommOS: plan free · public_repos 1 · members [desmondc9]
org issue types: Task, Bug, Feature (all enabled) — no Epic or Story
gh 2.107.0 · token scopes 'admin:public_key', 'gist', 'read:org', 'repo', 'workflow', 'write:packages'
gh project view 1 --owner UCommOS → "missing required scopes [read:project]"   (F7, unchanged)
```

Differences from §7: `allow_auto_merge` is now `false` (it was described as "auto-merge default"); gh was
2.106.1. Two of fourteen direct `gh api` calls failed with `TLS handshake timeout` (A9 confirmed); every
call succeeded through the local egress proxy, which later GitHub calls use.

### 13.4 API behaviour verified for the import tool

| Fact | How it was verified |
|---|---|
| `gh api --include` prints the status line and all response headers, then a blank line, then the JSON body — on success and on HTTP errors (exit 1, message on stderr); `X-Ratelimit-Remaining`, `X-Ratelimit-Reset` and `Link` are present | `GET …/labels?per_page=2` (200) and `GET …/issues/999999` (404) |
| Default API version `2022-11-28` (`X-Github-Api-Version-Selected`) | same responses |
| GraphQL `Issue.parent`, `Issue.subIssues`, `Issue.blockedBy`, `Issue.blocking` exist on this repository's schema | a query selecting them validated and returned `totalCount 0` |
| Sub-issues: `POST /repos/{owner}/{repo}/issues/{n}/sub_issues`, body `sub_issue_id` = the child's issue **id**; 201 created, 422 "Validation failed, or the endpoint has been spammed" | `github/rest-api-description` `main`, `info.version 1.1.4`, fetched 2026-12-16 |
| Dependencies: `POST /repos/{owner}/{repo}/issues/{n}/dependencies/blocked_by`, body `issue_id` = the blocking issue's id; `GET …/dependencies/blocked_by` lists blockers | same |
| Issue create: `title`, `body`, `labels` (names), `milestone` (number), `type` (issue-type name, silently dropped where unsupported) | same |
| Label create: `name` and `color` (hex without `#`), `description` ≤ 100 characters; milestone create: `title`, `state`, `description` | same |

### 13.5 License sources (for Phase 1 T3)

| File | Source | sha256 |
|---|---|---|
| `LICENSE-APACHE` | `https://www.apache.org/licenses/LICENSE-2.0.txt`; byte-identical to `fsfe/reuse-tool` `LICENSES/Apache-2.0.txt` | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` (11,358 bytes) |
| `LICENSE-MIT` (source text) | `spdx/license-list-data` `text/MIT.txt`; `https://spdx.org/licenses/MIT.txt` carries the same wording with different line wrapping | `b05785f9f18e6716bab63424b11454513b9943a222595b70411009202fc592b5` (1,078 bytes) |
| `LICENSE-MIT` (committed) | the source text with only line 3 changed to `Copyright (c) 2026 UCommOS contributors` (D6) | `af9f7d86857273c7470577110d9eb8aa23c2bff61ef0dcfbdc44960e0043627e` (1,077 bytes) |

## 14. Actions taken on 2026-12-16 (Phase 0 answers, Phase 1)

| Kind | Detail |
|---|---|
| Checkpoint A | The owner answered D1–D10 in the executing session; decision log in [spec.md](spec.md) §15 |
| Files written | `README.md`, `LICENSE-MIT`, `LICENSE-APACHE`, `.gitignore`, `.gitattributes` in the checkout; this task directory updated (decision log, this record) |
| Secret scan | `gitleaks dir .` over the whole tree including `plans/` (91 KB): no leaks; `gitleaks git --staged`: no leaks |
| Git commit | `d499cca63260ba3be3bfd1f8b96941733bc20e6b` — `chore: initialise repository (root commit)`, author = the owner's identity, trailers `Co-Authored-By: GLM-5.4 via OpenCode` and `Signed-off-by` |
| GitHub writes | Exactly one: `git push -u origin main` at 09:44:25 CST (plain push). API check afterwards: `commits/main` sha equals local `HEAD`; `isEmpty` = `false`; default branch `main` |
| Worktree | `~/Repos/worktrees/2026-12-16-0944-ucommos-m0-foundation`, branch `feature/m0-foundation` from `origin/main` at `d499cca`; this `plans/` directory moved into it; the session now works there |
| Not done | No issue, label, milestone, ruleset, Project or repository setting was created or changed; no token or permission change (D5: owner grants `project` scope later) |

## 15. Actions taken on 2026-12-16 (Phases 2–5)

| Kind | Detail |
|---|---|
| Checkpoint B | The owner approved the import for plan sha256 `ed4fb77883edbc0474e1423297ba34312346cf5203f16daf0c66f4ccd08de7c1` and chose `type:*` labels |
| Backlog import | `apply` 12:36–13:25 CST: 370 writes — 7 milestones, 26 labels, 118 issues, 102 sub-issue links, 117 blocked-by links — each with a journal entry `ok`; 0 unknown outcomes, 0 recoveries, 0 errors |
| Verification | `verify`: `ok=true` (118 issues with marker, 102 parent links, 117 blocked-by links, 0 problems). The same plan applied again: 0 written, 370 skipped. A new `plan` from live state: 0 operations, 0 findings |
| Exception issue | #119 created (decision D3); not in force until the owner's approving comment |
| Story evidence | Comment with the evidence links on #49 (`S00.01.01`) |
| Branch and pull request | `feature/m0-foundation` pushed; draft pull request #120 opened on `34814bd8f8967fec408abfb6d642916686b8a78d` |
| CI | Run 49728198168 on that commit: `policy`, `format-lint`, `test-x86_64`, `test-aarch64`, `license-security` all `success`; `uname -m` printed `x86_64` and `aarch64` on the respective runners |
| Reviews | Two independent read-only sessions; their findings and the commits that address them are recorded on #120 as an AI-generated advisory review |
| Not done | No ruleset, repository setting or Project item was created or changed; no token or permission change. `main` is unprotected until Phase 6 (risk R10) |

## 16. Actions taken on 2026-12-16 (Checkpoint C and the merge)

| Kind | Detail |
|---|---|
| Checkpoint C | The owner reviewed head `20c842b99aef` of #120, instructed the agent to squash-merge, approved applying the committed ruleset and settings files in Phase 6, and announced the approving comment on the exception issue #119 |
| Merge | #120 merged at 14:44:28 CST by the agent on that instruction (`gh pr merge --squash --match-head-commit 20c842b…`), squash commit `0a2537256c4f084fd48bc32d489fec38c9ab97ff`; instruction recorded as a comment on #120 |
| Post-merge | CI run 49737502115 on `main` (`push`): five checks `success`. Two Dependabot update jobs ran (`cargo`, `github-actions`) and opened no pull request |
| Branches | remote `feature/m0-foundation` deleted; the main checkout fast-forwarded to `0a253725`; a new worktree `2026-12-16-1447-ucommos-m0-protection` on `feature/m0-protection-and-gate` from `origin/main` for Phase 6 |
| Not verifiable by the agent | whether the issue forms render as forms (the "New issue" page needs a signed-in browser); the owner confirms it |

## 17. Actions taken on 2026-12-17 (Phase 6 re-inspection, read-only)

| Kind | Detail |
|---|---|
| Reads | `GET …/rulesets`, `GET …/issues/119` and its timeline and comments, `GET …/` (repository), `gh auth status`, GraphQL schema introspection, `git ls-remote origin refs/heads/main` — all through the local egress proxy |
| Ruleset | none exists: `GET …/rulesets` returns `[]` |
| Repository settings | unchanged since §13; every item of the approved list except the two already marked *set* is still pending |
| `main` | `0a2537256c4f084fd48bc32d489fec38c9ab97ff`, the squash commit of #120; no open pull request |
| Exception issue #119 | still open with **0 comments**; the timeline shows only the Project automation and two cross-references. The exception is therefore still not in force (GOVERNANCE.md §4) and the ruleset and the settings are still not applied |
| Token | scopes unchanged (`repo`, `workflow`, `read:org`, `gist`, `admin:public_key`, `write:packages`); no `project` scope. `projectItems` on an issue answers `INSUFFICIENT_SCOPES`, so the Project part stays blocked |
| Project views API | the schema has `createProjectV2View` (`projectId`, `name`, `layout`, `configuration.visibleFieldIds`) and `updateProjectV2View` (`viewId`, `name`, `layout`, `filter`, `configuration.visibleFieldIds`); `ProjectV2View` reads `groupByFields`, `sortByFields` and `verticalGroupByFields`, but no mutation sets them. Layouts: `TABLE_LAYOUT`, `BOARD_LAYOUT`, `ROADMAP_LAYOUT` |
| Writes of the re-inspection | none on GitHub; this record and the Phase 6 plan updated in the task worktree (`551bbe2`) |

## 18. Actions taken on 2026-12-17 (housekeeping after the merge)

None of these belongs to the blocked tasks T3–T7. Each was read back after it was done.

| Kind | Detail |
|---|---|
| Worktree of the bootstrap pull request | `git worktree remove` of `2026-12-16-0944-ucommos-m0-foundation` and `git branch -D feature/m0-foundation`, after `gh pr view 120` answered `MERGED` (by `desmondc9` at 06:44:28Z, merge commit `0a2537256c4f084fd48bc32d489fec38c9ab97ff`) and `git status --porcelain` printed nothing there. `git worktree list` afterwards shows the main checkout and this worktree only |
| Local import artifacts | the ignored `.ucomm-backlog/` of that worktree — the approved `plan.json`, the dry-run `report.md`, both journals, the verify report, the second plan and report, `apply.log` — copied to `.ucomm-backlog/m0-issues-2026-12-16/` in the main checkout `~/Repos/desmondc9-u-comm-os` before the removal (ignored there too). 10 files, equal `sha256sum` for each. On the copy, `jq -cjS . plan.json \| sha256sum` gives `ed4fb77883edbc0474e1423297ba34312346cf5203f16daf0c66f4ccd08de7c1`, the hash approved at Checkpoint B |
| Evidence comment on #49 | edited (`issues/comments/7760706614`). Its two document links pointed at `blob/feature/m0-foundation/…` and returned 404 once the branch was deleted; they point at `blob/0a253725…/plans/…` now (both 200), and the comment ends with a dated note that says so. No other evidence comment links to the deleted branch |
| Not done | everything that waits for the owner, as in §17 |
