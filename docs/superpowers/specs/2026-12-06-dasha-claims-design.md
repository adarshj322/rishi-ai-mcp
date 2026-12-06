# Dasha claims for the zero-human screen — design

**Date:** 2026-12-06
**Status:** approved
**Scope:** zero-human eval instrument only. No change to the v2 prompt, gate, or shipped code.

## Intent

The structured block checks placement claims only. Dasha windows are the largest remaining prose-only area, and the career questions depend on them. Add an optional `dashas` array to the block and check lord/window against `chart["dashas"]`.

## Schema

```json
CLAIMS:
{"claims":[...],
 "dashas":[{"level":"maha","lord":"Saturn","start":"2010-10-10","end":"2029-10-10"}]}
```

- `level`: `maha`, `antar`, `pratyantar`, `sukshma`, `prana`.
- `lord`: Sun–Ketu (not Lagna).
- `start`/`end`: ISO dates, start ≤ end.
- `dashas` is optional; a block with no `dashas` key stays valid.

## Checks

- Compare lord and window to `chart["dashas"][level]`.
- Mismatch: `maha Sun (chart: Saturn)` or
  `antar window 2024-01-01..2025-01-01 (chart: 2024-05-22..2027-03-29)`.
- Missing chart data or unknown level is an error, never a pass.
- A2 keys include `dasha:<level>:<lord>:<start>..<end>`.

## Non-goals

- No dasha-lord interpretation, antardasha nesting, or transit dasha.
- No validation of dasha dates beyond equality with the chart.
- No change to placement claims or the regex fallback.

## Risks

- The model may omit a dasha it asserted; that is a coverage limit.
- A chart without `dashas` makes every dasha claim an error; dashaflow always supplies it.
