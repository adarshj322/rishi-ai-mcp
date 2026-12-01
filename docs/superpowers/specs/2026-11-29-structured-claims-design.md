# Structured claims for the zero-human screen — design

**Date:** 2026-11-29
**Status:** proposed
**Scope:** zero-human eval instrument only. No change to `evals/prompts/doctrine_system.md`, the v2 gate, or shipped code.

## Intent

The sign/house checker is a candidate detector, not a gate: free-form readings mix D1, D9, D10 and karakamsha claims in one paragraph, and the fresh run's raw A1 failures were all scope attribution errors. Make the arm state its chart facts in a machine-readable block so A1/A2 can check every asserted claim deterministically.

## Goals

- Every zero-human reading ends with a parseable `CLAIMS` JSON block.
- A1 checks each structured claim against the exact chart, including varga and transit scope.
- A2 compares real vs decoy structured claim sets.
- Missing or malformed claims block is a visible failure, never a silent pass.
- Old saved readings still re-score through the regex fallback.

## Non-goals

- No change to the v2 protocol or its locked gate.
- No change to the shipped MCP/plugin behavior.
- No claim that structured claims are complete or that the reading is correct.
- No LLM claim-extraction pass.

## Approaches considered

1. **Required `CLAIMS` block in a zero-human-only prompt** — deterministic, auditable, one prompt to maintain. Risk: the arm may omit or malform the block.
2. **Post-hoc LLM claim extractor** — no prompt change, but adds another model and its own attribution errors.
3. **Parse the existing `GROUND` lines** — no prompt change, but those lines are free-form and caused the scope errors.

Recommended: 1. It is the only option that makes the claim set explicit at generation time.

## Design

New prompt `evals/prompts/zero_human_doctrine.md`: the existing doctrine plus a mandatory final section:

```
CLAIMS:
{"claims":[
  {"varga":"D1","scope":"natal","planet":"Sun","sign":"Sagittarius","house":11}
]}
```

- `varga`: `D1`, `D2`, `D3`, `D4`, `D7`, `D9`, `D10`, `D12`, `D16`, `D20`, `D24`, `D27`, `D30`, `D40`, `D45`, `D60`.
- `scope`: `natal` or `transit`.
- `planet`: `Sun`…`Ketu`, or `Lagna`.
- `sign`: canonical English sign.
- `house`: integer 1–12 for D1 natal; `null` otherwise.
- One claim per asserted chart fact. Interpretive statements are omitted.

Parser `parse_claims(text)`:
- Look for a `CLAIMS:` marker (case-insensitive), then the first balanced `{…}` after it.
- Also accept a fenced ` ```json ` block containing `"claims"`.
- Validate the schema; return `{claims, error}`. Missing or malformed → error.

Checker `check_structured_claims(claims, chart)`:
- Resolve natal vs transit and varga sign field (`d10_sign`, …).
- House checks only for D1 natal; varga houses are `null`/skipped.
- Contradiction strings use the same scope prefixes as the regex checker.

Integration:
- `screen_item` parses the real and decoy texts.
- If a block exists, A1/A2 use it; otherwise fall back to the regex `check_claims` (old texts).
- A1 pass requires no contradictions and at least one checked claim; a claims error is a fail with a distinct status.
- A2 uses structured claim keys; exercised requires both sides to have claims.

Report:
- Add a “Claims block” status (`ok`/`missing`/`malformed`) and keep the existing claims count.
- A1 failure text names the claims error, not a fabricated chart fact.

## Validation

- Unit tests: parser valid/missing/malformed/fenced; checker D1/D9/D10/transit/house; A1/A2 with fake structured texts; prompt file contains the block.
- 1-item smoke with `hy4-flash-free` @ max to measure parse compliance.
- 20-item A1/A2-only run if the smoke parses.
- Record the run and any parse failures in a new results directory.

## Risks

- Prompt compliance: mitigated by a strict parser and a visible failure status.
- The block may omit facts the prose asserts: A1 then under-checks; documented as a coverage limit, not a pass.
- More output tokens; arm is free, so cost is latency only.
