# `scripts/github` — backlog tooling

`ucomm_backlog` imports `docs/backlog/backlog.json` (the canonical seed: 16 epics,
32 features, 70 stories) into GitHub Issues of this repository and keeps the
ID → issue map in `docs/backlog/issue-map.json`. Python ≥ 3.10, standard library
only; GitHub is reached through `gh api` with an argument array, never a shell
string.

## Commands

Run from this directory (`scripts/github`):

```sh
python3 -m unittest discover -s tests -v          # unit tests, no network

python3 -m ucomm_backlog validate                 # structural validation of the seed, no network
python3 -m ucomm_backlog plan      --out plan.json --report report.md
python3 -m ucomm_backlog apply     --plan plan.json --approved-plan-sha <sha256 printed by plan>
python3 -m ucomm_backlog verify    --out verify.json
```

`--backlog FILE` and `--map FILE` default to the files in the repository root;
journals go to `.ucomm-backlog/` (not committed). Set `HTTPS_PROXY` when
`api.github.com` is not reachable directly.

| Exit code | Meaning |
|---|---|
| `0` | ok |
| `1` | invalid seed or plan |
| `2` | refused: approval missing or wrong, ambiguous match, conflict, item for review |
| `3` | API failure after bounded retries — safe to run the same command again |
| `4` | verification mismatch |

## Guarantees the tool is built around

- **Nothing is written without an approval.** `apply` refuses to start unless the
  sha256 of the plan file equals `--approved-plan-sha`, the plan was built from the
  seed file on disk, and the plan has no ambiguous match, conflict or item for review.
- **The approval is checked against live state, twice.** `apply` rebuilds the plan
  from its own snapshot and refuses when anything changed since the approval: a
  hand-edited managed region, a renamed issue, a new label. Only one `apply` runs at
  a time (a lock file next to the journal).
- **A lost answer never creates a duplicate.** GitHub does not deduplicate issue
  titles or markers, so a create is sent exactly once. When its answer is lost
  (timeout, dropped connection, 5xx) the importer re-reads live state: it takes over
  the object that exists, refuses when there are several, and repeats the create only
  when nothing was created.
- **Idempotent and resumable.** Every write is skipped when live state already shows
  it; re-running the same approved plan after an interruption creates nothing twice.
- **Humans own everything outside the markers.** The importer only replaces the text
  between `<!-- ucomm:managed-start -->` and `<!-- ucomm:managed-end -->`; a managed
  region edited by hand is reported as a conflict, never overwritten. Labels,
  sub-issue links and dependency links are only ever added, never removed.
- **Bounded and paced.** One call at a time, 60 s timeout, at most 5 attempts for
  reads and idempotent writes with backoff that honours `Retry-After`; at most 450
  content-creating requests per rolling hour (GitHub's secondary limit is 500).
- **Fail closed.** Endpoint paths are built from validated owner/name, issue numbers
  and IDs only; unknown flags, files as input and anything that is not exactly one
  endpoint are rejected before `gh` is started.

## Layout

| File | Responsibility |
|---|---|
| `ucomm_backlog/model.py` | load and validate the seed; creation order |
| `ucomm_backlog/render.py` | titles, bodies, managed region |
| `ucomm_backlog/reconcile.py` | seed vs. snapshot → plan (creates, updates, links, findings) |
| `ucomm_backlog/gh.py` | `gh api` runner (argument array, timeouts, retries), pacer, snapshot, writes |
| `ucomm_backlog/sync.py` | execute a plan: pacing, journal, ID map |
| `ucomm_backlog/verify.py` | post-conditions from live data |
| `ucomm_backlog/cli.py` | command line and exit codes |
| `tests/` | unit tests on a synthetic seed and an in-memory GitHub (`fakegh.py`) |
