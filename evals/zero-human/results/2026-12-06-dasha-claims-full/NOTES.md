# Clean dasha run (full) — 2026-12-06 query date, measured 2026-12-13

**Config:** arm `hy4-flash` @ max; no judge models; budget 120,000 per arm;
transport `opencode-go`; corpus `grounding.jsonl`; query date **2026-12-06** (pinned
and recorded in `results.json`); dashaflow 1.5.3; corrected zero-human prompt
(Vimshottari current-window only; varga-labelled lagnas).

## Results

| Check | Result |
|---|---|
| Claims block | **20/20 ok** |
| A1 | **20/20 pass**, 20/20 exercised, 0 contradictions, 0 claim errors |
| A2 | **18/20 pass**, 20/20 exercised |
| Dasha claims checked | **26** |

Arm output tokens: 1,127,247.

## A2 failures

- `v2-g-08` — decoy claims D2 Rahu in Cancer; the decoy chart has D2 Rahu in Leo.
  A genuine decoy-side contradiction.
- `v2-g-14` — claim overlap exactly **0.50** on a three-claim item; the rule is
  “less than half”, so it fails. Coarse-threshold artifact, not a decoy contradiction.

Every earlier A1 failure disappeared with the corrected prompt plus the fixed query
date: no Chara/Vimshottari confusion and no D1-lagna labelling errors on the real
readings.

## Supersedes

This replaces the projected corrected counts in
`../2026-12-06-dasha-claims/NOTES.md` (expected A1 19/20, A2 16/20). Measured
full-run A1/A2 is **20/20 and 18/20**.

## Caveats

- Arm `hy4-flash` (paid); the earlier free sibling was removed from OpenCode Go.
  Not directly comparable to the `hy4-flash-free` runs.
- Dasha coverage is the currently running Vimshottari window at the recorded query
  date. Re-scoring later must use the same `--query-date 2026-12-06`.
- The block covers placement + current dasha windows only; Chara/Yogini and
  past/future windows stay in prose.
- The block is a model-authored claim list; omissions are a coverage limit.
- A2 overlap is coarse on readings with only three claims.
- dashaflow used the Moshier fallback (no Swiss `.se1`).

## Boundary

Conformance and reliability only: chart-grounded, rule-faithful, internally
consistent — not validated against expert judgment. No reading-quality,
correspondence, or predictive claim.
