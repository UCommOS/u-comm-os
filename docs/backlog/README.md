# Agile backlog — canonical seed

[Master index](../../MASTER_PLAN.md) · [JSON backlog](backlog.json) · [GitHub import procedure](../08-github-project.md)

**16 Epics · 32 Features · 70 User Stories.** The entries were imported into GitHub Issues on 2026-12-16 with `scripts/github`; the ID → issue map is [issue-map.json](issue-map.json). GitHub Issues are the live ledger and this seed is the plan of record. Stable IDs must remain unchanged; dependencies reference story IDs. Priorities: P0 initial dual objectives, P1 desktop compatibility, P2 mobile/expansion. Risk R0/R1/R2 follows AI policy. Detailed acceptance and test requirements are in the linked epic files and JSON. Research completion is not support; optional experiments do not block required gates. M4 feasibility research may overlap M3 only after M2 gate.

| Epic | Milestone | Stories | Detail |
|---|---|---:|---|
| E00 Foundation & governance | M0 | 6 | [E00](E00.md) |
| E01 Omarchy platform and native hardware | M1 | 8 | [E01](E01.md) |
| E02 AI engineering and self-iteration | M1 | 9 | [E02](E02.md) |
| E03 Quality, security and CI | M1 | 4 | [E03](E03.md) |
| E04 Release and distribution | M1 | 2 | [E04](E04.md) |
| E05 Universal application runtime core | M2 | 5 | [E05](E05.md) |
| E06 Cross-ISA execution | M2 | 5 | [E06](E06.md) |
| E07 Application isolation and conformance | M2 | 3 | [E07](E07.md) |
| E08 Windows runtime and Proton | M3 | 8 | [E08](E08.md) |
| E09 Graphics compatibility | M3 | 1 | [E09](E09.md) |
| E10 macOS compatibility | M4 | 6 | [E10](E10.md) |
| E11 Unified app and desktop integration | M4 | 3 | [E11](E11.md) |
| E12 Mobile shared platform | M5 | 1 | [E12](E12.md) |
| E13 Android runtime | M5 | 2 | [E13](E13.md) |
| E14 iOS/iPadOS runtime | M5 | 4 | [E14](E14.md) |
| E15 OpenHarmony and continuous improvement | M6 | 3 | [E15](E15.md) |

## Dependency waves (topological, not calendar schedule)

A wave lists nodes whose dependencies are in earlier waves. Resource/phase gates and risk approvals still apply; parallel capacity is limited. Optional research can be skipped with an explicit status.

- Wave 1: S00.01.01
- Wave 2: S00.01.02, S00.02.02
- Wave 3: S00.02.01
- Wave 4: S00.02.03
- Wave 5: S00.02.04
- Wave 6: S01.01.01, S02.01.01, S03.01.01
- Wave 7: S01.01.02, S01.02.01, S01.03.01, S02.01.02, S02.01.03, S03.01.02
- Wave 8: S01.02.02, S01.03.02, S02.02.01, S02.03.01, S03.02.01
- Wave 9: S01.04.01, S01.04.02, S02.02.02, S03.02.02
- Wave 10: S02.02.03, S04.01.01
- Wave 11: S02.03.02
- Wave 12: S02.03.03
- Wave 13: S04.01.02
- Wave 14: S05.01.01, S07.01.02
- Wave 15: S05.01.02, S05.02.01
- Wave 16: S05.02.02, S07.01.01
- Wave 17: S05.02.03, S06.01.01, S06.02.01
- Wave 18: S06.01.02, S06.03.01
- Wave 19: S06.03.02
- Wave 20: S07.01.03
- Wave 21: S08.01.01, S10.01.01
- Wave 22: S08.01.02, S08.01.03, S08.02.01, S08.02.02, S09.01.01, S10.02.01, S10.02.02
- Wave 23: S08.03.01, S08.03.02
- Wave 24: S08.03.03
- Wave 25: S10.01.02
- Wave 26: S10.01.03, S10.03.01, S11.01.01
- Wave 27: S11.01.02
- Wave 28: S11.01.03
- Wave 29: S12.01.01, S13.01.01, S14.01.01
- Wave 30: S13.01.02, S14.01.02
- Wave 31: S14.01.03
- Wave 32: S14.02.01
- Wave 33: S15.01.01
- Wave 34: S15.01.02, S15.02.01
