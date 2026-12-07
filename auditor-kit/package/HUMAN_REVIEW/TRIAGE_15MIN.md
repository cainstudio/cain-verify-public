# 15-minute technical triage (optional, time-boxed, NOT a full audit)

Stop when the time is up and record what you did not reach.

| Min | Task | Record |
|---|---|---|
| 0–1 | Do the 42-second verdict (WORKSHEET_42S.md) | verdict |
| 1–4 | Read `KNOWN_LIMITATIONS.md` and `ASSURANCE_MODEL.md` (the table) | the 3 limitations you consider most material |
| 4–7 | Open `CLAIM_EVIDENCE_MATRIX.json`. For each claim, compare `status` with `cannot_establish` | any claim whose wording on the websites goes beyond its status |
| 7–9 | Open `EVIDENCE/platform_release_gates.json`. Check that `production_ready` is false and that GATE-2 and GATE-6 are BLOCKED | the gate statuses |
| 9–11 | Run `python3 -I TESTS/run_fixture_suite.py` | matched count; fixtures reproducible? |
| 11–13 | `python3 -I PLATFORM_AUDIT/site_probe.py --out probe.json` (read-only HTTP GETs) | status codes, and whether the kit hash matches on all 3 sites |
| 13–15 | Note what you would test first in a full audit (FULL_AUDIT_PLAN.md) | top 3 |

Triage result (tick one): [ ] nothing alarming within scope  [ ] concerns, listed below  [ ] integrity problem; stop
