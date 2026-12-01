# Structured-claims validation run — 2026-11-29

**Config:** arm `hy4-flash-free` @ max; no judge models; budget 120,000 per arm;
transport `opencode-go`; corpus `grounding.jsonl`; dashaflow 1.5.3.
Zero-human prompt with the required `CLAIMS` block.

## Results

| Check | Result |
|---|---|
| Claims block | **20/20 ok** (0 missing, 0 malformed) |
| A1 | **20/20 pass**, 20/20 exercised, 0 contradictions, 0 claim errors |
| A2 | **17/20 pass**, 20/20 exercised |

Arm output tokens: 1,095,679.

## A2 failures

- `v2-g-05` — decoy claims Rahu and Saturn in house 8; the decoy chart has both in
  house 5. A genuine decoy-side contradiction.
- `v2-g-08` — decoy claims D2 Mercury in Cancer; the decoy chart has D2 Mercury in Leo.
  A genuine decoy-side contradiction.
- `v2-g-13` — claim overlap exactly 0.50 with three claims on each side. The rule is
  “share less than half”, so this fails; with only three claims the overlap metric is
  coarse and this is a coverage/threshold artifact, not a decoy contradiction.

## What changed versus the regex runs

- A1 moved from 16/20 (degrees/dates only) and 18/20 (conservative regex) to **20/20**
  with every item exercised.
- The fresh sign/house run’s raw A1 failures disappeared because the arm now states
  the varga and scope explicitly; the checker no longer guesses from prose.
- A2 remains the harder check: the decoy readings sometimes contradict their own
  chart, which is exactly what the swap is meant to expose.

## Caveats

- dashaflow used the Moshier fallback (no Swiss `.se1`), so chart facts carry reduced
  ephemeris accuracy.
- The block covers **placement** claims only: sign, house, varga, transit. Dasha
  windows, yogas, dignities and shadbala stay in the prose and are not checked.
- The arm may omit a prose claim from the block; that is a coverage limit, not a pass.
- A2’s overlap metric is coarse on readings with only three claims.
- No A4 judge panel in this run. The earlier A4 panel was unstable at max/xhigh.

## Boundary

This run supports **conformance and reliability** claims only: chart-grounded,
rule-faithful, internally consistent — not validated against expert judgment. It does
not measure reading quality, correspondence to the person, or parity with a jyotishi.
