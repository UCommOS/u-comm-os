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

A second run of the importer over the same seed reports exactly these numbers when
nothing has changed on GitHub since.
