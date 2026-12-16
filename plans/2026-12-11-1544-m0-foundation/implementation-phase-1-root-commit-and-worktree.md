# Implementation — Phase 1: root commit and task worktree

| | |
|---|---|
| Goal | Give the empty repository a base branch so that everything after it can arrive through reviewed pull requests (precondition of `S00.02.01`; explicit owner approval D2) |
| Depends on | Phase 0 (D2 approved) |
| Estimate | 1 SP · ≤ 0.5 day |
| Covers in spec | §4.1, K1 |

## Tasks

- [x] T1 Confirm the target is still empty right before writing: `gh api repos/UCommOS/u-comm-os --jq '{size, default_branch}'`
      and `gh api repos/UCommOS/u-comm-os/branches --jq length` → `0`. If anything appeared meanwhile, stop
      and reconcile instead of pushing (never overwrite someone else's first commit).
      2026-12-16 09:43 CST: `size 0`, 0 branches, `git ls-remote origin` → 0 refs.
- [x] T2 `git init -b main` in `~/Repos/desmondc9-u-comm-os`; `git remote add origin git@github.com:UCommOS/u-comm-os.git`;
      verify with `git rev-parse --show-toplevel` that commands now resolve to this repository, not the ancestor.
      The checkout had already been initialised (unborn `main`, `.git` created 08:47 CST); this session added
      `origin` and verified the top level (`inspection-record.md` §13.1).
- [x] T3 Create the five files (table below). License texts are taken from an authoritative source and
      checked byte-for-byte; nothing else goes into the root commit. Sources and hashes: `inspection-record.md` §13.5.
- [x] T4 Stage by explicit path; `gitleaks` scan of the staged changes; `git commit -s` (DCO) with the
      AI trailer agreed in D7. Message: `chore: initialise repository (root commit)`. Gitleaks: no leaks.
- [x] T5 `git fetch origin` (expect no refs) then `git push origin main` — plain push, never forced.
      Pushed 2026-12-16 09:44:25 CST (`git push -u origin main`).
- [x] T6 Verify: `gh api repos/UCommOS/u-comm-os/commits/main --jq .sha` equals local `HEAD`;
      `gh repo view UCommOS/u-comm-os --json isEmpty` → `false`.
      Both equal `d499cca63260ba3be3bfd1f8b96941733bc20e6b`; `isEmpty` = `false`.
- [x] T7 Create the task worktree from fresh `origin/main`:
      `git worktree add -b feature/m0-foundation ~/Repos/worktrees/2026-12-11-1544-ucommos-m0-foundation origin/main`
      then move this `plans/` directory into the worktree and switch the session to it.
      Done as `~/Repos/worktrees/2026-12-16-0944-ucommos-m0-foundation` (the naming rule's creation
      timestamp, D9); `plans/` moved; the session works in the worktree.
- [x] T8 Record the root commit SHA and the push time in `implementation-phase-6-*.md` (risk R10: `main`
      is unprotected until the ruleset exists; only the single organisation member has write access).

## File changes

| File | Content |
|---|---|
| `README.md` | Name, one-paragraph mission, status box ("pre-alpha; planning baseline; no images, no supported devices, no compatibility claims"), note that governance and planning documents arrive with the bootstrap pull request |
| `LICENSE-MIT`, `LICENSE-APACHE` | Authoritative texts (D6) |
| `.gitignore` | `/target/`, `.worktrees/`, editor/OS metadata, logs, the import journal directory; no blanket `*.jar`; credential patterns only as a safety net |
| `.gitattributes` | `* text=auto eol=lf`, explicit binary markers for images, `LICENSES/** -diff` |

## Verification

```sh
git status --short                      # nothing unstaged, nothing untracked
git log --format='%H%n%an <%ae>%n%B' -1 # Signed-off-by and AI trailer present
gh api repos/UCommOS/u-comm-os/commits/main --jq .sha
git worktree list
```

## Stop conditions

Target no longer empty; push rejected; any secret flagged; owner approval absent or ambiguous.
