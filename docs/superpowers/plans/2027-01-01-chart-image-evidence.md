# Chart-image evidence ingestion Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a validated chart-image entry path to RishiAI so multimodal hosts can turn full or cropped Vedic chart images into either the existing deterministic cast pipeline or a contract-bound image-evidence reading.

**Architecture:** Host vision extracts one `ChartEvidencePacket` per chart; the new stateless MCP tool `validate_chart_evidence` validates, normalizes, checks consistency, and reports capabilities. Complete birth inputs route to the existing cast tools; otherwise the skill reads from normalized image evidence with capability gates and image-derived provenance. No image bytes or server-side OCR enter the MCP server.

**Tech Stack:** Python 3.10+, FastMCP (`mcp`), dashaflow helpers, pytest/unittest, existing skill reference files, `tools/build_plugin.py`.

**Spec:** `docs/superpowers/specs/2027-01-01-chart-image-evidence-design.md`

## Global Constraints

- No image bytes, paths, OCR, network calls, file I/O, or persistence in the validator; it is a pure stateless function over the packet.
- R1 grounds must cite normalized evidence fields; never invent missing chart facts, birth data, or ayanamsha; never claim an image-derived packet was engine-cast.
- Keep the single-file server pattern (`rishi_ai_mcp.py`); do not add dependencies.
- Existing R4/R5 behavior, fixed R6 artifacts, and the 5-tool plugin doctrine remain unchanged.
- New reference file is `skills/rishi-reading/references/chart-image-input.md`; `SKILL.md` must list it and the reference count tests must include it (9 doctrine files + README = 10 files).
- Support all existing ayanamsha variants accepted by the server: `lahiri`, `lahiri_icrc`, `true_citra`, `raman`, `krishnamurti`, `krishnamurti_vp291`, `yukteshwar`, `fagan_bradley`; unsupported/ambiguous labels are warnings, never silently mapped to Lahiri.
- Working tree has uncommitted v1.6.3 changes; do not discard or stage untouched files. Stage only the files for each task.
- Proposed release version is `1.7.0`; PyPI/plugin publishing stays owner-gated.

## Review Focus

- A user-supplied timezone/coordinate completing a partial birth header: expect a second validation and `birth.source` provenance, not a false claim that the image showed it.
- A chart-only cropped page with diagrams but no degrees/dashas: expect valid reduced-capability response and no fabricated dasha/varga claims.
- A multipage submission where one page is from a different chart: contradictory overlapping facts must be fatal; non-overlapping identity must be warned.
- A valid birth header with an unsupported/ambiguous ayanamsha label: expect no silent Lahiri cast.
- A packet with only planetary-sign placements and no Lagna: expect valid reduced capabilities, not a crash or fake house reading.

---

## File Structure

- Modify `rishi_ai_mcp.py` — add `validate_chart_evidence` and pure validation/normalization helpers; tool count 12 → 13.
- Create `tests/test_chart_evidence.py` — deterministic validator tests/fixtures.
- Modify `test_rishi_ai_mcp.py` — tool count expectation 12 → 13.
- Create `skills/rishi-reading/references/chart-image-input.md` — extraction schema, routing flow, readback, provenance, limits.
- Modify `skills/rishi-reading/SKILL.md`, `references/README.md` — image intake rule and manifest.
- Modify `skills/rishi-reading/contract.md`, `references/audit-checklist.md` — image-derived readings addendum and audit checks.
- Modify `packaging/hooks/reminder.txt`, `AGENTS.md`, `system_prompt.md` — image-path reminder/pointer language.
- Modify `README.md`, `CHANGELOG.md`, `rishi_ai_mcp.py` version and generated `plugin/`/manifest files via `tools/build_plugin.py`.
- Modify `tests/test_skill_manifest.py`, `tests/test_docs.py`, `tests/test_chart_image_skill.py` — doctrine/docs/provenance tests.

---

### Task 1: Validator core — schema, normalization, capabilities, birth routing

**Files:**
- Modify: `rishi_ai_mcp.py`
- Create: `tests/test_chart_evidence.py`
- Modify: `test_rishi_ai_mcp.py`

**Interfaces:**
- Produces: `validate_chart_evidence(evidence: Dict[str, Any]) -> Dict[str, Any]` returning keys `schema_version`, `valid`, `normalized`, `issues`, `capabilities`.
- Capability keys: `birth_cast`, `full_planetary_degrees`, `lagna_degree`, `nakshatra_pada`, `dashas` (`{"vimshottari": bool}`), `varga_charts` (`list[str]`), `shadbala`, `ashtakavarga`, `chalit`, `sign_house_only`.
- Issue shape: `{"severity": "fatal|warning|info", "code": str, "field": str, "message": str}`.

- [ ] **Step 1: Write failing tests**

Create `tests/test_chart_evidence.py` with a reusable `FULL_PACKET` fixture: `schema_version: "1.0"`, `images: [{"index": 1, "kind": "full_report", "chart_id": "c1"}]`, `ayanamsha: {"variant": "lahiri", "raw_text": "Lahiri", "status": "read"}`, `lagna: {"sign": "Aquarius", "degree": "05-20-17", "status": "read"}`, and all 9 canonical planets with signs/degrees/status. In a helper, fill each `nakshatra`/`pada` from `dashaflow.nakshatra.get_nakshatra(sign_index * 30 + degree)` (for lagna, Aquarius = sign index 10, absolute 305.338° → computed nakshatra/pada) so every pair in `FULL_PACKET` is engine-valid.

Add assertions:

```python
def test_valid_full_packet_returns_normalized_and_capabilities():
    result = validate_chart_evidence(FULL_PACKET)
    self.assertTrue(result["valid"])
    self.assertEqual(result["issues"], [])
    self.assertAlmostEqual(result["normalized"]["lagna"]["degree"], 5.338056, places=5)
    self.assertFalse(result["capabilities"]["birth_cast"])
    self.assertTrue(result["capabilities"]["full_planetary_degrees"])
    self.assertTrue(result["capabilities"]["lagna_degree"])
    self.assertTrue(result["capabilities"]["nakshatra_pada"])

def test_birth_cast_requires_complete_fields_and_preserves_user_source():
    packet = copy.deepcopy(FULL_PACKET)
    packet["birth"] = {"date": "1995-12-17", "time": "11:20:46",
                       "latitude": 21.1, "longitude": 72.49,
                       "timezone": "Asia/Kolkata",
                       "source": {"timezone": "user"}}
    result = validate_chart_evidence(packet)
    self.assertTrue(result["capabilities"]["birth_cast"])
    self.assertEqual(result["normalized"]["birth"]["source"]["timezone"], "user")
    packet["birth"]["timezone"] = None
    self.assertFalse(validate_chart_evidence(packet)["capabilities"]["birth_cast"])

def test_no_chart_facts_is_fatal_but_no_lagna_packet_is_valid():
    result = validate_chart_evidence({"schema_version": "1.0"})
    self.assertFalse(result["valid"])
    self.assertTrue(any(i["severity"] == "fatal" for i in result["issues"]))
    packet = copy.deepcopy(FULL_PACKET); packet.pop("lagna")
    result = validate_chart_evidence(packet)
    self.assertTrue(result["valid"])
    self.assertFalse(result["capabilities"]["lagna_degree"])
    self.assertTrue(result["capabilities"]["full_planetary_degrees"])
```

Also add `test_planet_abbreviations_and_degree_strings_normalize` (`"Su"` key → `"Sun"`, `"05-20-17"` → 5.338056), `test_invalid_schema_returns_fatal_issue_without_exception`, and update `test_rishi_ai_mcp.py::TestSlice3TransitWorkbench.test_tool_count_12` to assert 13 tools (rename to `test_tool_count_13`).

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest -q tests/test_chart_evidence.py test_rishi_ai_mcp.py::TestSlice3TransitWorkbench::test_tool_count_13`
Expected: import/attribute failure for `validate_chart_evidence` and 12 != 13.

- [ ] **Step 3: Implement minimal validator in `rishi_ai_mcp.py`**

Add `from dashaflow.nakshatra import get_nakshatra` and pure helpers:
- `CHARTS_KEYS` capability defaults; `SUPPORTED_AYANAMSHAS`; canonical planet map (`Su`, `Mo`, `Ma`, `Me`, `Ju`, `Ve`, `Sa`, `Ra`, `Ke` → canonical; canonical names accepted).
- `normalize` converts `DD-MM-SS`/`D-M-S` degree strings to decimal (`round(..., 6)`), canonicalizes planet keys/sign names/ayanamsha variant (`"Lahiri"` → `"lahiri"`), and copies fields, preserving missing/uncertain statuses.
- `validate_chart_evidence` decorated `@mcp.tool()`: checks packet is a dict and schema version `"1.0"`; collects fatal `SCHEMA_INVALID` / `UNSUPPORTED_SCHEMA_VERSION` / `NO_CHART_FACTS`; computes capabilities:
  - `birth_cast`: valid `YYYY-MM-DD` date, `HH:MM[:SS]` time, finite lat/lon in range, valid IANA timezone via `zoneinfo.ZoneInfo`, and supported ayanamsha variant if ayanamsha is present (missing ayanamsha is allowed for cast? Only if image has no ayanamsha; existing cast defaults Lahiri only if user didn't name another; for image path require supported printed variant or no variant? Keep a missing variant as non-cast unless user confirms; use supported variant only).
  - `full_planetary_degrees`: all 9 grahas have numeric degree in `[0,30)`.
  - `lagna_degree`: lagna degree numeric in `[0,30)`.
  - `nakshatra_pada`: all 9 grahas and lagna (if lagna present) have nakshatra name and pada valid; otherwise false.
  - `dashas.vimshottari`: non-empty valid dasha list (Task 2 adds detailed order validation; Task 1 can accept non-empty list with lord/start/end keys).
  - `varga_charts`: sorted keys of `charts` dict.
  - `shadbala`/`ashtakavarga`/`chalit`: truthy `supporting_tables` entries of those keys.
  - `sign_house_only`: `charts.d1` houses present and not `full_planetary_degrees`.
Return `normalized` even when no issues; for fatal schema/corruption return `normalized: {}` and all-false capabilities.

- [ ] **Step 4: Run tests to verify pass**

Run: `python -m pytest -q tests/test_chart_evidence.py test_rishi_ai_mcp.py`
Expected: PASS.

- [ ] **Step 5: Commit only task files**

```bash
git add rishi_ai_mcp.py tests/test_chart_evidence.py test_rishi_ai_mcp.py
git commit -m "feat: add chart evidence validator tool"
```

---

### Task 2: Validator consistency and conflict rules

**Files:**
- Modify: `rishi_ai_mcp.py`
- Modify: `tests/test_chart_evidence.py`

**Interfaces:**
- Consumes `validate_chart_evidence` from Task 1.
- Adds issue codes; exact required codes asserted below.

- [ ] **Step 1: Write failing tests**

Add tests in `tests/test_chart_evidence.py`:

```python
def test_degree_and_sign_inconsistency_is_fatal():
    packet = copy.deepcopy(FULL_PACKET)
    packet["planets"]["Sun"]["degree"] = 31.0
    result = validate_chart_evidence(packet)
    self.assertFalse(result["valid"])
    self.assertIn("DEGREE_OUT_OF_RANGE", [i["code"] for i in result["issues"]])

def test_nakshatra_pada_mismatch_is_fatal():
    packet = copy.deepcopy(FULL_PACKET)
    packet["planets"]["Sun"]["nakshatra"] = "Ashwini"
    packet["planets"]["Sun"]["pada"] = 1
    result = validate_chart_evidence(packet)
    self.assertFalse(result["valid"])
    self.assertIn("NAKSHATRA_MISMATCH", [i["code"] for i in result["issues"]])

def test_conflicting_page_occupancy_is_fatal():
    packet = copy.deepcopy(FULL_PACKET)
    packet["charts"] = {"d1": {"houses": [
        {"house": 1, "sign": "Aquarius", "planets": ["Sun"]}
    ]}}
    result = validate_chart_evidence(packet)
    self.assertFalse(result["valid"])
    self.assertIn("CONFLICTING_FACTS", [i["code"] for i in result["issues"]])

def test_unsupported_ayanamsha_is_warning_and_disables_birth_cast():
    packet = copy.deepcopy(FULL_PACKET)
    packet["birth"] = {"date": "1995-12-17", "time": "11:20:46",
                       "latitude": 21.1, "longitude": 72.49,
                       "timezone": "Asia/Kolkata"}
    packet["ayanamsha"] = {"variant": "kp", "raw_text": "KP", "status": "read"}
    result = validate_chart_evidence(packet)
    self.assertTrue(result["valid"])
    self.assertIn("AYANAMSHA_UNSUPPORTED", [i["code"] for i in result["issues"]])
    self.assertFalse(result["capabilities"]["birth_cast"])

def test_multipage_identity_warning_and_bad_dasha_disables_capability():
    packet = copy.deepcopy(FULL_PACKET)
    packet["images"] = [{"index": 1, "kind": "chart_only"},
                        {"index": 2, "kind": "supporting_table"}]
    result = validate_chart_evidence(packet)
    self.assertIn("IDENTITY_UNVERIFIED", [i["code"] for i in result["issues"]])
    packet["images"][0]["chart_id"] = packet["images"][1]["chart_id"] = "c1"
    packet["dashas"] = {"vimshottari": [
        {"level": 1, "lord": "Venus", "start": "1995-12-17", "end": "2015-12-17"},
        {"level": 1, "lord": "Mars", "start": "2015-12-17", "end": "2022-12-17"}]}
    result = validate_chart_evidence(packet)
    self.assertIn("DASHA_SEQUENCE_INVALID", [i["code"] for i in result["issues"]])
    self.assertFalse(result["capabilities"]["dashas"]["vimshottari"])

def test_duplicate_planet_aliases_fatal():
    packet = copy.deepcopy(FULL_PACKET)
    packet["planets"]["Su"] = packet["planets"]["Sun"]
    result = validate_chart_evidence(packet)
    self.assertFalse(result["valid"])
    self.assertIn("DUPLICATE_PLANET", [i["code"] for i in result["issues"]])
```

(`AYANAMSHA_UNSUPPORTED` is the canonical code; keep the spelling consistent in implementation and tests.)

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest -q tests/test_chart_evidence.py`
Expected: new assertions FAIL (codes/checks absent).

- [ ] **Step 3: Implement validation checks**

Add pure helpers:
- Degree range and normalized sign/degree check; `get_nakshatra(sign_index * 30 + degree)` comparison (case/space-insensitive names; use canonical names from `dashaflow.constants.NAKSHATRAS`; unknown/alias names warn but do not crash).
- Alias duplicate detection before normalization; `DUPLICATE_PLANET` fatal.
- Cross-check `charts.d1` planet/sign occupancy against canonical planet signs; mismatch -> `CONFLICTING_FACTS` fatal.
- Ayanamsha: supported list from Global Constraints; unknown/unsupported variant -> warning `AYANAMSHA_UNSUPPORTED` and `birth_cast` false; ambiguous label -> warning `AYANAMSHA_AMBIGUOUS` and `birth_cast` false.
- Multi-image: if `len(images) > 1` and image entries lack a single shared non-empty `chart_id`, warning `IDENTITY_UNVERIFIED`; conflicting chart occupancy still fatal.
- Dasha: validate period sequence in Vimshottari order (`Ketu, Venus, Sun, Moon, Mars, Rahu, Jupiter, Saturn, Mercury` cyclic) and chronological start/end; invalid sequence/order disables `capabilities.dashas.vimshottari` with `DASHA_SEQUENCE_INVALID` warning; never fatal to the whole chart.
- Keep fatal only for malformed schema, invalid/contradictory chart facts, duplicate planets, or no usable chart facts; missing optional sections are capability false, not errors.

- [ ] **Step 4: Run tests and full existing suite**

Run: `python -m pytest -q tests/test_chart_evidence.py test_rishi_ai_mcp.py`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add rishi_ai_mcp.py tests/test_chart_evidence.py
git commit -m "feat: validate chart evidence consistency and capabilities"
```

---

### Task 3: Skill reference and image-intake doctrine

**Files:**
- Create: `skills/rishi-reading/references/chart-image-input.md`
- Modify: `skills/rishi-reading/SKILL.md`, `skills/rishi-reading/references/README.md`
- Modify: `tests/test_skill_manifest.py`
- Create: `tests/test_chart_image_skill.py`

**Interfaces:**
- Consumes `validate_chart_evidence` and its capability/issue names from Tasks 1–2.
- Produces extraction + routing instructions consumed by the skill.

- [ ] **Step 1: Write failing tests**

Create `tests/test_chart_image_skill.py` asserting:
```python
def test_reference_exists_and_lists_schema_contract():
    text = REFS.joinpath("chart-image-input.md").read_text()
    for literal in ("Chart Evidence Packet", "validate_chart_evidence",
                    "schema_version", "birth_cast", "image-derived provenance",
                    "Chart readback", "never fill missing"):
        self.assertIn(literal, text)

def test_skill_manifest_lists_new_reference():
    text = SKILL_MD.read_text()
    self.assertIn("references/chart-image-input.md", text)
    self.assertIn("validate_chart_evidence", text)

def test_two_path_routing_and_no_invention_rules():
    text = REFS.joinpath("chart-image-input.md").read_text().lower()
    for phrase in ("birth-details path", "image-evidence path",
                   "never transcribe redacted", "unsupported or ambiguous",
                   "identity-unverified", "no lagna", "image was not engine-cast"):
        self.assertIn(phrase, text)
```
Update `tests/test_skill_manifest.py`: expected on-disk files 10 (9 doctrine + README), doctrine length 9.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest -q tests/test_chart_image_skill.py tests/test_skill_manifest.py`
Expected: missing file/count 9 != 10.

- [ ] **Step 3: Write reference and update skill**

Create `skills/rishi-reading/references/chart-image-input.md` with:
- full `ChartEvidencePacket` schema groups/field names from the design doc: `schema_version`, `images[{index, kind, chart_id?}]`, `birth` (per-field `source` image/user), `ayanamsha`, `lagna`, `planets`, `charts`, `dashas`, `supporting_tables`, `extraction_notes`;
- extraction rules (read visible text only; normalize abbreviations/degrees; never transcribe redacted fields; never infer missing degrees/places/timezones; one packet per chart; redaction stays missing);
- two paths and exact routing after validation (birth-cast only when `capabilities.birth_cast` true; ask/merge user-supplied fields with `source: user` and revalidate; unsupported/ambiguous ayanamsha falls back to image-evidence and warning; otherwise image-evidence mode);
- fatal/warning handling, chart readback requirement, confirmation for uncertain/central fields, supported claim capabilities, no Lagna/sign-only limits;
- image-derived provenance wording: source = uploaded chart image, image count/page types, ayanamsha if shown, validator tool version, plugin version, extraction date, explicitly **not engine-cast**; never print an engine/commit that did not cast;
- R1 grounds cite normalized evidence paths; withheld/UNSUPPORTED for absent fields; no claim from missing dasha/varga/strength tables; existing R4/R5/R6 artifacts unchanged;
- one short example extraction skeleton and readback example.

Update `SKILL.md` with one concise image intake sentence in the flow/tool section and add the reference bullet in `## References`; update `references/README.md` manifest table with the new file and load trigger.

- [ ] **Step 4: Run tests and footprint**

Run: `python -m pytest -q tests/test_chart_image_skill.py tests/test_skill_manifest.py tests/test_footprint.py`
Expected: PASS; SKILL.md body + schema footprint remains under 3000.

- [ ] **Step 5: Commit**

```bash
git add skills/rishi-reading/references/chart-image-input.md skills/rishi-reading/SKILL.md skills/rishi-reading/references/README.md tests/test_chart_image_skill.py tests/test_skill_manifest.py
git commit -m "docs: add chart image evidence skill reference"
```

---

### Task 4: Contract, audit, hook, and host reminder alignment

**Files:**
- Modify: `skills/rishi-reading/contract.md`, `skills/rishi-reading/references/audit-checklist.md`, `packaging/hooks/reminder.txt`, `AGENTS.md`, `system_prompt.md`
- Modify: `tests/test_chart_image_skill.py` (or docs tests)

**Interfaces:**
- No new code; doctrine must not conflict with existing R1–R6.

- [ ] **Step 1: Write failing doctrine tests**

Add to `tests/test_chart_image_skill.py`:
```python
def test_contract_addendum_rules_present():
    contract = CONTRACT.read_text().lower()
    for phrase in ("image-derived readings", "validate_chart_evidence",
                   "not engine casts", "image-derived provenance",
                   "withhold or flag", "r4 bans"):
        self.assertIn(phrase, contract)

def test_audit_and_hook_allow_validator_path():
    audit = REFS.joinpath("audit-checklist.md").read_text().lower()
    for phrase in ("image-derived", "validator result", "capabilities respected",
                   "image source", "no engine/recast claims"):
        self.assertIn(phrase, audit)
    reminder = Path("packaging/hooks/reminder.txt").read_text()
    self.assertIn("validate_chart_evidence", reminder)
    self.assertIn("cast_vedic_chart", reminder)
    for path in ("AGENTS.md", "system_prompt.md"):
        text = Path(path).read_text().lower()
        self.assertIn("validate_chart_evidence", text)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest -q tests/test_chart_image_skill.py`
Expected: phrases missing.

- [ ] **Step 3: Update doctrine**

- Add short `## Image-derived readings` addendum to `contract.md` after R6: rules from design (validated packet only; R1 evidence field paths; missing/ambiguous withheld or flagged; birth-cast authority; image provenance not engine cast; no invention; R4/R5 unchanged; invalid if claiming cast/inventing).
- Add image-mode reviewer checks to `audit-checklist.md`: validator result present/valid, capability gates respected, extraction uncertainty/redaction recorded, image-derived provenance correct, no engine/recast claim.
- Update `packaging/hooks/reminder.txt` to: `No chart, no reading. Cast cast_vedic_chart first with complete birth details, or validate uploaded chart-image evidence with validate_chart_evidence before interpreting.` (preserve build_plugin hook rendering).
- Update `AGENTS.md` tool/workflow pointer and `system_prompt.md` minimap to mention the validator path and image-derived provenance; keep `system_prompt.md` under 400 words.
- Update `references/refusal-triggers.md` only if a test/spec requirement needs image-specific refusal language; do not duplicate full rules.

- [ ] **Step 4: Run tests and build hook check**

Run: `python -m pytest -q tests/test_chart_image_skill.py tests/test_docs.py tests/test_minimap.py`
Then: `python tools/build_plugin.py` (syncs generated plugin skills/hooks) and `python tools/build_plugin.py --check`
Expected: PASS, no manifest drift.

- [ ] **Step 5: Commit**

```bash
git add skills/rishi-reading/contract.md skills/rishi-reading/references/audit-checklist.md packaging/hooks/reminder.txt AGENTS.md system_prompt.md skills/rishi-reading/references/refusal-triggers.md plugin hooks hooks.json tests/test_chart_image_skill.py
git commit -m "docs: bind chart-image evidence to contract and audit"
```
(Only stage files actually changed.)

---

### Task 5: Release docs, version 1.7.0, and final verification

**Files:**
- Modify: `README.md`, `CHANGELOG.md`, `rishi_ai_mcp.py` (`__version__ = "1.7.0"`), generated `.mcp.json`/`plugin/` manifests
- Modify: `tests/test_docs.py` (if needed) and `tests/test_chart_evidence.py` (final integration/edge tests)

**Interfaces:**
- Final release version and docs must describe 13 tools and image paths.

- [ ] **Step 1: Write failing release/docs tests**

Add/update tests asserting:
```python
def test_readme_documents_chart_image_validation():
    text = Path("README.md").read_text()
    for literal in ("validate_chart_evidence", "chart image",
                    "image-derived", "1.7.0"):
        self.assertIn(literal, text)

def test_version_is_1_7_0_and_plugin_pins_match():
    self.assertEqual(rishi_ai_mcp.__version__, "1.7.0")
    self.assertIn("rishi-ai-mcp==1.7.0", Path("plugin/.mcp.json").read_text())
```
(Existing `test_build_plugin.py` verifies all templates/renders if regenerated.)

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest -q tests/test_chart_evidence.py tests/test_docs.py`
Expected: new assertions FAIL.

- [ ] **Step 3: Implement release docs/version**

- Bump `__version__` to `1.7.0` in `rishi_ai_mcp.py`.
- Add `## [1.7.0] - 2027-01-01` to CHANGELOG with feature summary and honest limits (host vision required; no server OCR/image storage; image readings not engine-cast; realistic coverage depends on visible fields; no user data committed).
- Update README: mention 13 tools, `validate_chart_evidence`, image workflow/host vision requirement, two paths, privacy/no-image-storage, provenance distinction; update tool list/docs references. Keep existing install docs/tests intact.
- Run `python tools/build_plugin.py` to sync plugin skills/manifests/hooks and pins; verify `--check`.
- Update tests that pin tool count/version/manifest if not already (only if failing because expected values changed).

- [ ] **Step 4: Final verification gate**

Run all of:
```bash
python -m pytest -q
ruff check --select E,F,W,I,UP,B --ignore E501 tools/ tests/ evals/
python tools/build_plugin.py --check
python -m unittest tests.test_footprint -v
python tools/tier1_check.py
```
Expected: all green (existing suite plus new tests; no regressions). Do not commit user chart images/PII. Record manual acceptance results separately when examples are attached in a multimodal host.

- [ ] **Step 5: Commit release files**

```bash
git add README.md CHANGELOG.md rishi_ai_mcp.py .mcp.json plugin/ tests/...
git commit -m "release: v1.7.0 chart image evidence"
```
(Stage only files changed for this task.)

---

## Self-review against spec

- Covered: validator schema/normalization/capabilities, consistency/conflict/dasha/identity/ayanamsha/no-lagna checks, user-supplied birth fields with provenance, two routing paths, skill extraction/readback/claim gating, image provenance and contract/audit/hook updates, release/docs/tests, privacy/no image storage, and manual acceptance note for chat attachments.
- Type/name consistency: `validate_chart_evidence(evidence: Dict[str, Any])`, capability keys, issue codes, reference name, version 1.7.0 are fixed across tasks.
- `tools/chart_claims.py` is intentionally untouched (eval-only cast checker); image readings are checked by validator/skill/audit, not claimed as engine-verified.
- Existing v1.6.3 uncommitted work is not part of this plan and must not be staged accidentally.
