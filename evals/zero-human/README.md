# Zero-human conformance screen

**Claim boundary:** chart-grounded, rule-faithful, internally consistent — not validated against expert judgment.

**Verdict:** see [`VERDICT.md`](VERDICT.md) — conformance only; no reading-quality or
correspondence claim.

**Product scope:** the structured `CLAIMS` block is an eval instrument only. The shipped
`rishi-reading` contract (R6) requires a grounds appendix and a fixed output order; the
plugin does not emit `CLAIMS` and ships no claims checker.

This screen exists for the case where no human expert budget is available. It runs on generated
readings and public resources only. It is a diagnostic, not a substitute for the v2/v2r claim gate.

## What it runs

- **A1 — deterministic chart-fact checks.** Extract chart-fact claims from each reading and
  recompute them against the engine. A contradiction fails the reading. With the zero-human
  prompt, the reading must end with a `CLAIMS` JSON block; A1 checks each structured claim,
  including varga and transit scope, plus an optional `dashas` array for the currently running
  Vimshottari maha–prana lord and window. The checker covers degrees, dates, signs and houses;
  D10/D9 and transit claims are scoped when labelled, and relative houses ("from Moon") are
  skipped. Aspects, yogas and dignities are not checked. Old readings without a block fall
  back to the regex checker.
- **A2 — chart-swap.** Generate a reading from the real chart and one from a shifted decoy chart
  (12 hours and 15 days, transit date included). If the two readings make the same chart claims,
  the pipeline is not reading the chart. With structured claims, A2 compares the two claim sets
  directly; it fails on identical texts and reads as "not exercised" when either side asserts no
  claim.
- **A4 — multi-model judge consistency.** Repeat a clause-level judge across three model families
  and K trials. Report agreement and judge errors. This is **consistency**, not quality, and never
  a validity claim.
- **A3 — public exam harness.** Score a model on keyed public questions (BaziQA, CUET-PG). This is
  a competence screen, not a reading-quality measure. See `tools/public_exam_screen.py`.
- **A5 — AI Delphi rubric pre-pass.** Persona panels propose rubric items and report disagreement.
  Without a human panel, dissent fidelity is unmeasurable; report panel disagreement only. See
  `tools/ai_delphi.py`.
- **A7 — public-resource inventory.** What each free corpus licenses and cannot. See
  `public_resources.md`.

## What it does not claim

No reading quality, no correspondence to the person, no predictive truth, no parity with a
jyotishi. A4 measures agreement among judges; a panel can agree on the same wrong thing. The
screen's honest sentence is the claim boundary above.

## Run

```bash
python tools/zero_human_screen.py --cases evals/v2/cases --limit 5 --out /tmp/zero-human
```

Model IDs are exact. `--arm-reasoning` sets the arm effort (`none`, `default`, `max`, ...).
`--judge-models` accepts `model` or `model:effort` entries, e.g.
`deepseek-v4.1-flash:max,muse-spark-1.3-contributor:xhigh`.

Add `--resume` to continue an interrupted run. The screen writes `<out>/partial.json`
after every item and removes it on success. A partial from a different model,
effort, budget or corpus is refused rather than mixed in.

`--query-date` (default today) pins the chart cast date used for dasha checks. It is
recorded in the run config, and resuming with a different date is refused.

The report is written to `<out>/report.md`; the machine-readable results to `<out>/results.json`.

## Results

| date | commit | items | A1 pass | A2 pass | A4 agreement | notes |
|---|---|---|---|---|---|---|
| 2026-11-21/22 | `0dc419c` | 20 | 16/20 | 14/20 | 12/20 | `hy4-flash-free` max; 3 judges; 0 fabrications; A1/A2 clean when exercised; A4 unstable, 0 judge errors |
| 2026-11-22 | `21071d2` | 20 | 18/20 | 17/20 | not run | sign/house checker; conservative re-score: 0 real A1 contradictions, 18 exercised; A2 one decoy derived-relation artifact |
| 2026-11-29 | `47d999b` | 20 | 20/20 | 17/20 | not run | structured claims: 20/20 blocks ok; A1 0 contradictions; A2 3 failures (2 decoy contradictions, 1 overlap 0.50) |
| 2026-12-06 | `9ba39df` | 20 | 17/20 | 14/20 | not run | dasha claims (initial prompt): 20/20 blocks ok, 29 dasha checks; Chara/varga-lagna label failures |

Full report: `results/2026-11-21-grounding-hy4-crossfamily/report.md`;
interpretation: `results/2026-11-21-grounding-hy4-crossfamily/NOTES.md`.
Post-hoc sign/house re-score on the saved texts: 93 claims, 0 contradictions.

Sign/house run: `results/2026-11-22-grounding-sign-house/report.md`;
conservative re-score: `results/2026-11-22-grounding-sign-house/RESCORE.md`.

Structured-claims run: `results/2026-11-29-structured-claims/report.md`;
interpretation: `results/2026-11-29-structured-claims/NOTES.md`.

Dasha run (initial prompt): `results/2026-12-06-dasha-claims/report.md`;
interpretation: `results/2026-12-06-dasha-claims/NOTES.md`;
corrected-prompt rerun: `results/2026-12-06-dasha-claims/rerun-fixed-prompt/report.md`.

Clean full run (corrected prompt, query_date 2026-12-06):
`results/2026-12-06-dasha-claims-full/report.md`;
interpretation: `results/2026-12-06-dasha-claims-full/NOTES.md` — measured A1 20/20,
A2 18/20, superseding the projected corrected counts.
