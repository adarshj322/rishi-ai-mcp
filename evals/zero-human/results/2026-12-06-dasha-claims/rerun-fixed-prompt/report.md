# Zero-human conformance screen

**Claim boundary:** chart-grounded, rule-faithful, internally consistent — not validated against expert judgment.

| Check | Pass |
|---|---|
| A1 chart-fact | 2/2 |
| A2 chart-swap | 2/2 |
| A4 judge consistency | not run |

Arm output tokens: 126289

## Per item

| Item | Block | A1 | Claims | Dashas | Contradictions | A2 | Claim overlap | A4 agreement | A4 clauses |
|---|---|---|---|---|---|---|---|---|---|
| v2-g-03 | ok | pass | 9 | 3 | — | pass | 0.05 | not run | not run |
| v2-g-19 | ok | pass | 2 | 0 | — | pass | 0.00 | not run | not run |

A1 exercised: 2/2; A2 exercised: 2/2

## Limits

- A1 checks degrees, dates, signs and houses. Aspects, yogas and dignities are not checked.
- A1 scopes D10/D9 and transit claims when labelled; relative houses ("from Moon") and ambiguous trailing-varga claims are skipped.
- A1 counts a reading as pass only when it asserted at least one checkable claim; zero claims read as not exercised.
- A2 requires both readings to assert at least one numeric, sign or house claim; otherwise it reads as not exercised, not chart-blind.
- A2 shifts birth time by 12 hours and date by 15 days so sign claims diverge.
- Dasha checks compare lord and window only; no interpretation.
- A2 shows chart sensitivity, not chart truth.
- A missing or malformed claims block is an A1 failure when the zero-human prompt is used.
- A4 measures agreement among judges. A panel can agree on the same wrong verdict.
- Nothing here measures reading quality or correspondence to the person.

## Provenance

- arm_model: hy4-flash
- arm_reasoning: max
