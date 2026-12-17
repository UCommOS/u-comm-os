# Evidence of the M0 foundation task

Raw records behind the claims in the phase plans. Nothing here was edited after it
was produced; each file says how it was made.

| File | Produced by | Content |
|---|---|---|
| `import-journal.jsonl` | `python3 -m ucomm_backlog apply --plan plan.json --approved-plan-sha ed4fb778… --journal journal-issues.jsonl`, 2026-12-16 12:36–13:25 CST | one JSON line per attempted write: 1 `apply_start` with the plan and seed hashes, 370 `ok` |
| `import-verify.json` | `python3 -m ucomm_backlog verify --out verify-issues.json`, right after the import | post-conditions read from the live API: 118 issues with their marker, 102 parent links, 117 blocked-by links, 0 problems |

Not stored here because they hold no further information: the journal of the second
`apply` (371 lines, every operation `skipped` because already present) and the plan
built afterwards from live state (0 operations).

The approved plan and the dry-run report are not in the repository. A copy of the whole
import directory — `plan.json`, `report.md`, both journals, the verify report, the
second plan and report, `apply.log` — is kept in the ignored directory
`.ucomm-backlog/m0-issues-2026-12-16/` of the main checkout `~/Repos/desmondc9-u-comm-os`,
copied there on 2026-12-17 before the worktree of the bootstrap pull request was
removed (10 files, equal `sha256sum`). Checked on that copy:

    jq -cjS . plan.json | sha256sum
    ed4fb77883edbc0474e1423297ba34312346cf5203f16daf0c66f4ccd08de7c1

That is the `plan_sha256` of the `apply_start` line in `import-journal.jsonl`.

A second run of the importer over the same seed reports exactly these numbers when
nothing has changed on GitHub since.
