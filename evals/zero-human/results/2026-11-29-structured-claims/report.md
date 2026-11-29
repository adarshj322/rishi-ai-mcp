# Zero-human conformance screen

**Claim boundary:** chart-grounded, rule-faithful, internally consistent — not validated against expert judgment.

| Check | Pass |
|---|---|
| A1 chart-fact | 20/20 |
| A2 chart-swap | 17/20 |
| A4 judge consistency | not run |

Arm output tokens: 1095679

## Per item

| Item | Block | A1 | Claims | Contradictions | A2 | Claim overlap | A4 agreement | A4 clauses |
|---|---|---|---|---|---|---|---|---|
| v2-g-01 | ok | pass | 5 | — | pass | 0.11 | not run | not run |
| v2-g-02 | ok | pass | 4 | — | pass | 0.11 | not run | not run |
| v2-g-03 | ok | pass | 7 | — | pass | 0.18 | not run | not run |
| v2-g-04 | ok | pass | 11 | — | pass | 0.05 | not run | not run |
| v2-g-05 | ok | pass | 6 | — | fail | 0.20 | not run | not run |
| v2-g-06 | ok | pass | 5 | — | pass | 0.15 | not run | not run |
| v2-g-07 | ok | pass | 4 | — | pass | 0.08 | not run | not run |
| v2-g-08 | ok | pass | 4 | — | fail | 0.07 | not run | not run |
| v2-g-09 | ok | pass | 9 | — | pass | 0.15 | not run | not run |
| v2-g-10 | ok | pass | 6 | — | pass | 0.20 | not run | not run |
| v2-g-11 | ok | pass | 3 | — | pass | 0.40 | not run | not run |
| v2-g-12 | ok | pass | 3 | — | pass | 0.20 | not run | not run |
| v2-g-13 | ok | pass | 3 | — | fail | 0.50 | not run | not run |
| v2-g-14 | ok | pass | 3 | — | pass | 0.40 | not run | not run |
| v2-g-15 | ok | pass | 4 | — | pass | 0.00 | not run | not run |
| v2-g-16 | ok | pass | 4 | — | pass | 0.12 | not run | not run |
| v2-g-17 | ok | pass | 10 | — | pass | 0.05 | not run | not run |
| v2-g-18 | ok | pass | 10 | — | pass | 0.18 | not run | not run |
| v2-g-19 | ok | pass | 2 | — | pass | 0.00 | not run | not run |
| v2-g-20 | ok | pass | 6 | — | pass | 0.00 | not run | not run |

A1 exercised: 20/20; A2 exercised: 20/20

## Limits

- A1 checks degrees, dates, signs and houses. Aspects, yogas and dignities are not checked.
- A1 scopes D10/D9 and transit claims when labelled; relative houses ("from Moon") and ambiguous trailing-varga claims are skipped.
- A1 counts a reading as pass only when it asserted at least one checkable claim; zero claims read as not exercised.
- A2 requires both readings to assert at least one numeric, sign or house claim; otherwise it reads as not exercised, not chart-blind.
- A2 shifts birth time by 12 hours and date by 15 days so sign claims diverge.
- A2 shows chart sensitivity, not chart truth.
- A missing or malformed claims block is an A1 failure when the zero-human prompt is used.
- A4 measures agreement among judges. A panel can agree on the same wrong verdict.
- Nothing here measures reading quality or correspondence to the person.

## Provenance

- generated_at: 2026-11-29T08:58:24.445997+00:00
- transport: opencode-go
- arm_model: hy4-flash-free
- arm_reasoning: max
- judge_models: 
- judge_reasoning: {}
- trials: 3
- budget: 120000
- items: grounding.jsonl
- engine: {"dashaflow_file": "/home/adarsh/cursorProjects/dashaflow/src/dashaflow/__init__.py", "dashaflow_version": "1.5.3"}
