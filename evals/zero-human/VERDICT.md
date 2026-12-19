# Zero-human conformance screen — verdict

**Date:** 2026-12-15
**Claim under test:** chart-grounded, rule-faithful, internally consistent — **not**
validated against expert judgment.

## What is validated

| Arm | Evidence | Result |
|---|---|---|
| A1 chart facts | 20 grounding items, `hy4-flash` @ max, query date 2026-12-06 | **20/20 pass**, 0 contradictions, 26 dasha checks |
| A2 chart swap | Same 20 items, 12h + 15d decoy | **18/20 pass**, 20/20 exercised |
| A3 BaziQA (Chinese analogue) | 200 official-key contest items | **64/200 = 0.32** (random 0.25) |
| A3 CUET 2026 (Vedic) | 75 items, official NTA key | `hy4-flash` **0.573**; `deepseek-v4.1-flash` **0.880** at minimal effort (clean best) |
| A4 judge panel | 8 split items, 3 judges, 3→5 trials | **diagnostic only**: mean pairwise 0.60 → 0.62 → 0.74 (max→default→minimal), 0–2/8 pass |
| A7 resources | Inventory | complete |

## What is not validated

- **Reading quality** or whether a jyotishi would call a reading good.
- **Correspondence** to the person or predictive truth. No outcome labels, no
  public rated chart–person–text corpus.
- **Yogas, dignities, aspects, shadbala, Chara/Yogini dasha** — prose only; the
  structured block covers placements and the current Vimshottari window.
- **CUET text fidelity** — option order is verified, but the OCR is
  orthographically noisy; CUET scores are indicative, not a published benchmark.
- **A5 AI Delphi** — deliberately not run; an LLM panel cannot fail and has no
  human dissent to compare against.

## The honest sentence

> The screen shows the readings are chart-grounded, rule-faithful and internally
> consistent on this corpus. It does not show they are good readings.

## Product scope

The `CLAIMS` block and the checker are eval instruments. The shipped `rishi-reading`
contract (R6) already requires a grounds appendix and a fixed output order; the plugin
does not emit `CLAIMS` and ships no claims checker. No product change is planned.

## What would change the verdict

- A public, expert-rated chart–person–text corpus large enough to serve as a
  frozen criterion.
- A published Vedic judge-validation study showing AI judges track competent
  jyotishis on the interpretive layer.
- A construct that is purely checkable, where deterministic checks suffice.

Until one of those exists, the claim boundary stands.
