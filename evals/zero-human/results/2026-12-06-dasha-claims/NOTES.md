# Dasha-claims run — 2026-12-06

**Config:** arm `hy4-flash` @ max (the free sibling `hy4-flash-free` was removed
from OpenCode Go); no judge models; budget 120,000 per arm; 20 grounding items;
dashaflow 1.5.3; zero-human prompt with the `dashas` array.

## Results (raw run)

| Check | Result |
|---|---|
| Claims block | **20/20 ok** |
| A1 | **17/20** |
| A2 | **14/20** |
| Dasha claims checked | **29** |

Arm output tokens: 1,107,882.

## A1 failures

- `v2-g-03` — four contradictions because **Chara** dasha claims were compared to
  Vimshottari. The block had no `system` field; the prompt now restricts the array
  to Vimshottari. Re-run with the fixed prompt: **A1/A2 pass**, 3 dasha checks.
- `v2-g-19` — four D1-lagna contradictions because D2/D9 lagna claims were labelled
  `varga: D1`. The prompt now says to label each lagna with its varga. Re-run with
  the fixed prompt: **A1/A2 pass**.
- `v2-g-09` — **genuine**: D24 Moon in Aries vs chart Taurus. Remains a contradiction.

With the fixed prompt, the expected A1 is **19/20** (only `v2-g-09` fails).

## A2 failures

- `v2-g-04` — decoy-side dasha contradictions (Venus maha vs chart Saturn).
- `v2-g-09` — real-side D24 contradiction.
- `v2-g-13`, `v2-g-14` — claim overlap exactly **0.50** on three-claim items; the
  rule is “less than half”, so they fail. This is a coarse-threshold artifact, not
  a decoy contradiction.
- `v2-g-03`, `v2-g-19` — fixed by the corrected-prompt re-runs.

With those re-runs, the expected A2 is **16/20**.

## Caveats

- The arm is `hy4-flash` (paid); the previous free model was removed mid-project.
  The run is not directly comparable to earlier `hy4-flash-free` runs.
- Dasha coverage is Vimshottari only. Chara and Yogini claims stay in the prose and
  are not checked.
- The block is still a model-authored claim list; omissions are a coverage limit.
- A2’s overlap metric is coarse on readings with only three claims.
- dashaflow used the Moshier fallback (no Swiss `.se1`).

## Boundary

Conformance and reliability only: chart-grounded, rule-faithful, internally
consistent — not validated against expert judgment. No reading-quality,
correspondence, or predictive claim.
