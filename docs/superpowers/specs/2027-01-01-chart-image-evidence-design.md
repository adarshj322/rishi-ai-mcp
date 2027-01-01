# Chart-image evidence ingestion — design

**Date:** 2027-01-01  
**Status:** proposed; awaiting human approval  
**Feature size:** major feature (proposed release v1.7.0)

## Intent and why

Let RishiAI accept uploaded Vedic chart images and produce a reading with the same
ground-truth discipline it already uses from structured birth details. Users
often share only a chart image — commonly with birth date, time, and location
redacted for privacy — or a cropped page from a larger astrology report. The
same underlying Jyotish facts appear in different layouts, tables, and page
sets across sites.

Two entry paths are required:

1. **Birth-details path:** if complete, readable birth inputs are present in
   the image (date, time, latitude/longitude, timezone), run the existing
   deterministic pipeline unchanged.
2. **Image-evidence path:** otherwise, extract the visible Vedic chart facts
   from the image into a canonical evidence packet, validate them
   deterministically, and interpret from that evidence under the existing
   contract with explicit source provenance and capability limits.

The feature must not invent missing chart facts, recover redacted birth data,
or present image-derived facts as a fresh engine cast.

## Goals

- Accept one or more Vedic chart images per conversation, including full
  traditional report pages and partial/cropped pages.
- Support dynamic layouts, site designs, redactions, and the common page types
  observed in the examples: Lagna/Navamsha charts, planetary positions,
  Vimshottari dasha tables, Ashtakavarga, Chalit, Shadbala, Shodashvarga, and
  additional varga charts.
- Preserve accurate readings where the image carries the facts needed for the
  claim; clearly withhold degree-, nakshatra-, dasha-, varga-, or
  strength-dependent claims where the image does not carry them.
- Keep the image on the host side. The MCP server receives only extracted,
  structured evidence for validation; it never stores or uploads the image.
- Keep all R1–R6 guarantees: grounds for every factual claim, plain uncertainty,
  hard R4 bans, R5 remedy restraint, and complete R6 artifacts.
- Add deterministic validation tests and a documented host-vision extraction
  contract.

## Non-goals

- Server-side OCR, CV, image parsing, or a cloud vision API in the MCP server.
- Reconstructing redacted birth details, guessing a birth location or timezone,
  or deriving missing chart fields by numerology/AI inference.
- Automatic reading of every possible astrology site or script in v1; the
  schema is layout-agnostic and accepts broad Vedic chart providers, but there
  are no hard-coded site parsers.
- Transit, muhurtha, compatibility, or other birth-cast tools from a static
  chart image that does not provide the required inputs. Those requests ask for
  the missing data or a compatible chart.
- Changing R4 sensitive-topic behavior, verification policy, or predictive
  claims. Image provenance does not license stronger claims.
- Storing uploaded images or building a persistent chart library.

## Constraints and current system

- **Current MCP server:** `rishi_ai_mcp.py` exposes 12 deterministic tools; all
  require structured input (birth details, dates, or partner details). There is
  no image input path or vision dependency.
- **Current skill:** `skills/rishi-reading/` is one skill with progressive
  disclosure through `references/`. `SKILL.md` requires tool-computed data and
  says the model interprets but never calculates. `chart-walk-order.md` locks
  per-domain tool order.
- **Current contract:** R1 requires grounds or UNSUPPORTED; R2 requires plain
  uncertainty; R4 hard-bans fear, death/longevity predictions, and
  medical/legal/financial advice; R6 requires grounds appendix, calibration
  footer, disagreement log, and provenance line.
- **Hosts:** Claude Code, Codex, and OpenCode on multimodal models. The user
  supplies chart images through the host chat; the host model sees the image.
  Host models differ in vision quality; the MCP server cannot assume a raw
  image path or base64 payload is available.
- **Observed input variance from representative examples:** palette and fonts
  differ; some images have a full birth/panchang header and others are cropped
  without a header; some pages contain only one chart or one table; redactions
  can remove name, place, date, or coordinates while leaving the chart intact.
  Some images show North/South Indian diagram styles, graha abbreviations,
  degree-within-sign strings such as `05-20-17`, nakshatra/pada columns, and
  two-digit dasha dates.

## Approaches considered

### A. Host-vision extraction + RishiAI deterministic validator (chosen)

The multimodal host model reads the image(s) into a strict **Chart Evidence
Packet** following a schema in the skill. A new MCP tool,
`validate_chart_evidence`, validates, normalizes, cross-checks, merges pages,
and reports capabilities/limits. The skill routes to the existing cast path
when complete birth inputs exist, otherwise uses image-evidence mode.

**Trade-offs:** best support for arbitrary layouts and crops; no new server
OCR/vision dependencies; no new cloud data flow; deterministic validator tests;
matches the existing skill + MCP architecture. Extraction accuracy depends on
the host vision model, so the packet carries per-field status and requires
readback/confirmation for ambiguous fields.

### B. Server-side OCR/CV parser

An MCP tool accepts an image path or bytes and parses tables/diagram geometry
itself with OCR and CV libraries.

**Why not now:** brittle across site layouts, redactions, fonts, image crops,
and two diagram families; large dependency/install footprint; diagram geometry
and abbreviations are harder than recognizing the text tables; host models
already handle layout variation better. Can be a later fallback for a known
family of table-only pages, behind the same Evidence Packet interface.

### C. External vision API inside the MCP server

The server sends the image to a hosted multimodal API and validates the result.

**Why not:** requires API keys/network/cost, sends sensitive chart images off
the user's machine, conflicts with the local privacy posture, and expands host
review/security burden. Not appropriate for this feature.

### Rejected separately

- Site-specific template parsers: high maintenance and fail on the long tail.
- Reverse-engineering birth time/place from a chart: privacy violation and
  unreliable; not a valid way to run the existing cast tools.

## Proposed design

### 1. Two paths, one evidence layer

The skill first inspects the image(s) and builds one `ChartEvidencePacket` per
chart (merging pages from the same chart). It calls
`validate_chart_evidence(evidence)` before any astrology interpretation.

Routing after validation:

- **Birth-details path (preferred when available).** If the packet contains
  complete `birth.date` (`YYYY-MM-DD`), `birth.time` (`HH:MM[:SS]`),
  `birth.latitude`, `birth.longitude`, and an IANA `birth.timezone`, the skill
  follows the existing flow: read the image only to obtain inputs, call
  `cast_vedic_chart` and any required existing tools, and produce a normal
  reading. The cast is the calculation authority. If the image and cast
  disagree materially, record the discrepancy in the disagreement log and
  proceed from the deterministic cast (or ask the user if key birth inputs are
  ambiguous). The image is never used to bypass casting when valid inputs are
  available. If timezone or coordinates are missing/ambiguous, ask one short
  question; never guess a location or timezone. Each birth field carries a
  `source` (`image` or `user`); user-supplied values are merged into the packet
  and validated again before casting, and provenance must not describe them as
  read from the image. If the user cannot/will not supply them, use
  image-evidence mode. If the image names an unsupported or ambiguous ayanamsha
  variant, do not cast with Lahiri silently: ask the user to disambiguate an
  ambiguous label, or fall back to image-evidence mode with an explicit
  ayanamsha warning for an unsupported variant.
- **Image-evidence path.** If birth inputs are incomplete or redacted, use the
  normalized image evidence only. Do not call birth-cast tools with fabricated
  inputs. Claims are limited by the validator's capability report; missing
  facts are unavailable, not inferred.

### 2. New MCP tool: `validate_chart_evidence`

Signature (single-file server convention; dict input to avoid double-encoded
strings and allow the host to pass the extracted object):

```python
@mcp.tool()
def validate_chart_evidence(evidence: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and normalize a host-extracted Vedic chart evidence packet."""
```

It is stateless and does no network/file I/O. It returns:

```json
{
  "schema_version": "1.0",
  "valid": true,
  "normalized": { "...canonical evidence packet..." },
  "issues": [
    {"severity": "fatal|warning|info", "code": "...", "field": "...", "message": "..."}
  ],
  "capabilities": {
    "birth_cast": false,
    "full_planetary_degrees": true,
    "lagna_degree": true,
    "nakshatra_pada": true,
    "dashas": {"vimshottari": true},
    "varga_charts": ["d1", "d9"],
    "shadbala": false,
    "ashtakavarga": true,
    "chalit": true,
    "sign_house_only": false
  }
}
```

Fatal validation issues prevent interpretation and ask for a clearer image or
missing inputs. Warnings permit a limited reading with the affected fields
flagged/withheld. The tool does not produce an astrological reading, does not
calculate positions, and does not enrich missing chart facts; it only validates,
normalizes units/names, merges pages, and checks internal consistency.

### 3. Chart Evidence Packet schema (summary)

The full schema and extraction instructions live in a new skill reference,
`references/chart-image-input.md`. Top-level groups:

- `schema_version`: `"1.0"`.
- `images`: one entry per attached page/image — `index`, `kind`
  (`full_report | chart_only | supporting_table | varga_sheet | unknown`), and
  optional `site_hint` (advisory only; never used to decide validation).
- `birth`: optional object with `date`, `time`, `place` (if visible),
  `latitude`, `longitude`, `timezone`, a status for redacted/missing fields, and
  per-field `source` (`image` or `user`). Redacted values stay absent; do not
  fill from world knowledge. If the user supplies missing fields in chat, add
  them with `source: "user"` and call the validator again.
- `ayanamsha`: canonical variant (one of RishiAI's supported variants when the
  printed name matches) plus raw printed text and status; unsupported/ambiguous
  variants are reported, never silently mapped to Lahiri. An unsupported printed
  variant blocks the cast path and uses image-evidence mode with a warning; an
  ambiguous label requires user clarification or image-evidence mode.
- `lagna`: sign, degree within sign, optional nakshatra/pada, source image.
- `planets`: canonical graha names (`Sun`, `Moon`, `Mars`, `Mercury`,
  `Jupiter`, `Venus`, `Saturn`, `Rahu`, `Ketu`) with sign, degree-in-sign,
  optional nakshatra/pada, optional retrograde, optional house; each field or
  group carries a status (`read`, `uncertain`, `missing`). Outer planets may be
  present in an `extras` field but are ignored for Jyotish interpretation.
- `charts`: diagram evidence for Lagna/D1, Navamsha/D9, and other varga
  diagrams — layout style if obvious (`north_indian`, `south_indian`,
  `unknown`), and house/sign/planet occupancy as visible. Use the diagram
  layout only to read placements; never infer missing degrees from it.
- `dashas`: visible Vimshottari tables (and any named other systems), periods
  with lord, start/end raw and normalized dates where unambiguous, level, and
  source image. Absent tables stay absent.
- `supporting_tables`: any visible Ashtakavarga, Chalit, Shadbala, Shodashvarga,
  or other table values with their column/header labels and source image.
- `extraction_notes`: short list of what was illegible/ambiguous/cropped.

Extraction rules:

- Use the image's own words/numbers; do not reformat a sign into a different
  zodiac, infer a missing degree from a house, or convert a two-digit year
  unless the header context makes it unambiguous. Keep raw display strings
  where parsing is uncertain.
- Normalize only deterministic representations: graha abbreviations to
  canonical names, sign names, degree-within-sign decimal values, and
  recognized ayanamsha labels. Record both raw and normalized values when
  helpful.
- Never transcribe redacted/masked fields from inference or external lookup.
- Multiple images from one chart merge into one packet. The host groups pages it
  believes belong to the same chart; the validator checks overlapping facts for
  contradictions. Contradictory overlapping facts are a fatal conflict. If
  pages do not overlap enough to establish identity (e.g. cropped Shadbala sheet
  with no lagna), the packet proceeds with an identity-unverified warning
  rather than inventing or rejecting an identity; the readback states the
  limitation. The host must not combine clearly different charts into one
  packet.

### 4. Validation rules

The validator checks, at minimum:

- Schema/version and supported canonical values; malformed packets return fatal
  issues rather than being partially guessed.
- Numeric ranges: signs valid, degree within `[0, 30)`, pada `1..4` where
  present, house `1..12`, no duplicate graha rows. A missing lagna is not fatal
  by itself: a planetary-positions-only packet is valid with reduced
  capabilities (no house-, lagna-, or ascendant-dependent claims; sign-level
  planetary themes remain possible). It is fatal only when no usable chart
  facts remain or required facts contradict each other.
- Internal consistency when fields coexist: sign vs degree range, nakshatra/pada
  vs degree (using the engine's existing deterministic helpers where available),
  Lagna diagram occupancy vs planetary positions/Chalit where both present,
  varga table dimensions, dasha tables (lord sequence, non-overlapping
  chronological windows, levels), Ashtakavarga row/column shape, and chart
  identity across pages.
- Birth inputs are marked `birth_cast` capable only when date, time, lat/lon,
  and timezone are all present and parseable. Place name alone is not a cast
  input.
- No check fabricates or fills a missing value. If a table is absent, its
  capability is false. If parser ambiguity exists, return a warning and leave
  the field `uncertain`.

Validation messages are deterministic, named by code/field, and concise. The
list of exact codes can be settled during implementation.

### 5. Skill flow and readback

Add `references/chart-image-input.md` and register it in `SKILL.md` and
`references/README.md`. Update `SKILL.md` with a short image-intake rule pointing
to it.

Flow when an image is attached or referenced:

1. Load the image reference; determine whether one chart or multiple charts are
   present. Extract one packet, merging same-chart pages; mark redactions.
2. Call `validate_chart_evidence`.
3. If fatal issues: stop before any reading; state exactly what could not be
   read and ask for a clearer image or birth details.
4. If `capabilities.birth_cast`: ask only for missing birth inputs if the user
   wants the full cast path; otherwise call the existing `cast_vedic_chart` flow
   and keep the packet as source/readback. Use the image's ayanamsha when
   named; never silently mix variants.
5. If image-evidence mode:
   - Show a compact **chart readback** before interpretation: Lagna, ayanamsha
     (or unavailable), key planetary placements/degrees, which chart pages were
     read, and unavailable/uncertain sections.
   - If any central field is `uncertain`, conflicting, or missing in a way that
     changes the answer, ask the user to confirm/correct it before the reading.
   - Use normalized evidence as the grounds source. Apply the existing
     `rishi-reading` references where their required fields exist; map evidence
     fields to the same concepts (houses, dignity, dashas, vargas, strength).
     Do not claim missing tables or calculations.
   - For diagram-only/sign-level evidence, answer only sign/house-level themes
     and name what would be needed for degree/nakshatra/dasha/varga precision.
6. End every reading with the normal R6 artifacts. Provenance explicitly says
   the chart was read from an uploaded image and was not engine-cast; include
   ayanamsha if shown, source image count/page types, validator version, plugin
   version, and extraction date. Never print an engine version/commit that did
   not cast this chart.

The existing hook reminder must change from “cast `cast_vedic_chart` first” to
recognize the validator path, e.g. "No chart, no reading. Cast
cast_vedic_chart first when birth details are complete, or validate uploaded
chart image evidence with validate_chart_evidence." Update `system_prompt.md`
and `AGENTS.md` pointer language so the image path is not treated as a
contract violation.

### 6. Contract and provenance updates

Add a short **image-derived readings** addendum to `contract.md` (without
loosening R1–R6):

- Image facts may ground claims only after `validate_chart_evidence` has
  accepted them (no fatal issues) and with a clear image-derived provenance
  line. They are not engine casts.
- R1 grounds in image mode cite the normalized evidence field path (for example
  `evidence.planets.Sun.sign` or `evidence.charts.d1.house[10]`) and print the
  corresponding value in the grounds appendix. A claim whose needed field is
  absent is withheld or tagged UNSUPPORTED; sign-only evidence may support
  sign-level claims but not degree-, nakshatra-, dasha-, varga-, or
  strength-dependent claims. `tools/chart_claims.py` remains an eval-only cast
  checker in v1 and is not modified; image readings are checked by the
  validator, skill rules, and audit checklist, not presented as engine-verified.
- If birth inputs are complete, the deterministic cast remains the calculation
  authority; image facts are a readback/cross-check.
- If a required fact is absent/ambiguous/conflicting, withhold or flag it; never
  fill it from intuition or outside lookup. R4 bans and R5 remedy restraint are
  unchanged.
- A reading whose provenance pretends an image-derived packet was engine-cast,
  or that invents missing chart data, is invalid.

Update `references/audit-checklist.md` with image-mode checks: validator result
present, capabilities respected, extraction uncertainty/redaction recorded,
provenance states image source, and no engine/recast claims. Update
`references/refusal-triggers.md` only where image absence/conflict creates a
chart-absent or unverifiable-grounds refusal; do not duplicate core rules.

### 7. Hosts and packaging

- Requires a multimodal host model. If the host model cannot inspect images,
  say so and ask for birth details or a supported image; do not silently switch
  to OCR.
- The image remains in the host chat; only the extracted JSON is passed to the
  MCP tool. The server does not receive or save image bytes/paths.
- Add `validate_chart_evidence` to the server (12 → 13 tools), tool docs, and
  README. The plugin doctrine remains centred on the five core reading tools;
  the validator is a shared ingestion gate for the image path.
- Bump package to `1.7.0`; regenerate plugin manifests and pins via
  `tools/build_plugin.py`; update README install/doctrine docs, CHANGELOG, skill
  manifest tests, tool-count test, and hook reminder fixtures.

## Validation and test plan

- Deterministic unit tests for `validate_chart_evidence`:
  - complete valid packet → normalized, capabilities all true where present;
  - complete birth inputs → `birth_cast` true; missing timezone/coordinates →
    false;
  - partial/cropped packet/sign-only diagram → valid with reduced capabilities;
  - contradictory degree/sign or nakshatra/pada, duplicate graha, invalid range,
    unsupported ayanamsha, bad dasha order, inconsistent multi-page identity →
    expected fatal/warning codes;
  - stateless/no file/network side effects.
- Skill/document tests:
  - reference manifest lists the new reference and schema tokens;
  - hook reminder includes the validator path;
  - contract addendum/audit checklist mention image provenance and no
    fabricated missing data;
  - tool count is 13 and existing 12-tool tests/docs updated.
- Fixtures: create synthetic/anonymized `ChartEvidencePacket` JSON fixtures from
  the example layouts, without names, places, or other PII. The example images
  are conversation attachments, not repo assets; automated tests must run from
  synthetic packet fixtures. If manual acceptance needs files, the user can
  provide/attach them in the test session; do not commit personal chart images
  unless explicitly approved.
- Manual acceptance with multimodal hosts on the supplied example images:
  - full report with birth header → cast path; validation/readback agrees with
    cast;
  - full chart-only page → image-evidence path; lagna, grahas, degrees,
    nakshatras, and dasha tables read correctly; unsupported claims absent;
  - cropped single chart → sign/house-level-only response, explicit missing
    fields;
  - redacted location/name → no attempted recovery; image path works;
  - multi-page Shadbala/Shodashvarga → merged correctly or flagged if pages
    conflict.
- Existing suite: all unit tests, `tools/build_plugin.py --check`, footprint,
  and CI ruff scope stay green.

## What is left to the builder

- Exact schema field names/JSON Schema artifact and concise extraction prompt
  text in the reference, using the groups above as the contract.
- Exact validation issue-code names and helper structure inside the single-file
  server.
- Wording of the compact readback and the specific confirmation prompts for
  ambiguous fields.
- Exact grouping identifier/field name if the host wants to label a multi-page
  set; the required behavior is one packet per chart, overlap contradictions
  fatal, and non-overlapping identity unverified.
- Synthetic fixture packets for the example layouts; no PII.
- Whether any small deterministic helper (already present in the engine) can
  validate nakshatra/pada vs degree; do not add chart calculations to the
  validator beyond validation/normalization.
