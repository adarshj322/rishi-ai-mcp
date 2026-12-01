# Structured Claims Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a required `CLAIMS` JSON block to zero-human readings so A1/A2 can check sign, house, varga and transit claims deterministically, with a regex fallback for old texts.

**Architecture:** A new zero-human-only prompt appends a machine-readable claim block. A new `tools/structured_claims.py` parses and checks it. `zero_human_screen.screen_item` uses structured claims when the block is present; the CLI requires the block and the v2 prompt/gate are untouched.

**Tech Stack:** Python 3.10+, pytest, existing `dashaflow` chart JSON, `chart_claims.SIGNS`.

**Spec:** `docs/superpowers/specs/2026-11-29-structured-claims-design.md`

## Global Constraints

- Do not modify `evals/prompts/doctrine_system.md`, `tools/eval_scoring.py`, or the v2 protocol.
- Claim schema: `varga` in `D1,D2,D3,D4,D7,D9,D10,D12,D16,D20,D24,D27,D30,D40,D45,D60`; `scope` in `natal,transit`; `planet` in `Sun,Moon,Mars,Mercury,Jupiter,Venus,Saturn,Rahu,Ketu,Lagna`; `sign` a known English or Sanskrit sign; `house` an int 1–12 for D1 natal, otherwise `null`.
- Missing or malformed block with `require_claims=True` is an A1 failure, never a silent pass.
- Old saved readings without a block re-score through the regex fallback when `require_claims=False`.
- Tests are offline; no network calls.
- Commit after every task.

## Review Focus

- Model omits the block or wraps it in prose: the parser must find the marker/fence; absence is a visible failure.
- Model uses Sanskrit sign names inside JSON: the checker must canonicalize via `chart_claims.SIGNS`.
- Model puts a house on a D9/D10 claim: that is a schema error, not a D1 house check.
- Transit claim with no transit block: uncheckable, reported as an error, not a pass.
- Old result text with no block must fall back only when `require_claims=False`; the CLI must pass `True`.

---

### Task 1: Zero-human prompt with the required block

**Files:**
- Create: `evals/prompts/zero_human_doctrine.md`
- Test: `tests/test_zero_human_docs.py` (append)

**Interfaces:**
- Produces: the prompt file loaded by `zero_human_screen.main`.

- [ ] **Step 1: Write the failing test**

```python
def test_zero_human_prompt_requires_claims_block():
    root = pathlib.Path(__file__).resolve().parents[1]
    text = (root / "evals" / "prompts" / "zero_human_doctrine.md").read_text()
    assert "CLAIMS:" in text
    for field in ("varga", "scope", "planet", "sign", "house"):
        assert field in text
    assert "D10" in text
```

- [ ] **Step 2: Run it and watch it fail**

Run: `python -m pytest tests/test_zero_human_docs.py::test_zero_human_prompt_requires_claims_block -q`
Expected: FAIL with `FileNotFoundError`.

- [ ] **Step 3: Create the prompt**

Copy the 20 lines of `evals/prompts/doctrine_system.md`, then append:

```markdown
## Structured claims (required)

After the provenance line, output exactly one block:

CLAIMS:
{"claims":[{"varga":"D1","scope":"natal","planet":"Sun","sign":"Sagittarius","house":11}]}

List every chart-factual claim you made, one object per claim. Use D1–D60 for the
varga, natal or transit for the scope, Sun–Ketu or Lagna for the planet, an English
sign name, and a house 1–12 only for D1 natal (otherwise null). Omit interpretive
statements. The block must be valid JSON; a fenced ```json block after CLAIMS: is
also accepted.
```

- [ ] **Step 4: Run the test**

Run: `python -m pytest tests/test_zero_human_docs.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add evals/prompts/zero_human_doctrine.md tests/test_zero_human_docs.py
git commit -m "feat(evals): zero-human prompt with required claims block"
```

---

### Task 2: Claim parser

**Files:**
- Create: `tools/structured_claims.py`
- Create: `tests/test_structured_claims.py`

**Interfaces:**
- Consumes: `chart_claims.SIGNS`.
- Produces: `parse_claims(text: str) -> dict` with `{"claims": list[dict], "error": str | None}`.

- [ ] **Step 1: Write the failing tests**

```python
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
from structured_claims import parse_claims

def test_parse_marker_block():
    text = 'Reading.\nCLAIMS:\n{"claims":[{"varga":"D1","scope":"natal","planet":"Sun","sign":"Sagittarius","house":11}]}'
    out = parse_claims(text)
    assert out["error"] is None
    assert out["claims"][0]["planet"] == "Sun"
    assert out["claims"][0]["house"] == 11

def test_parse_fenced_block():
    text = 'Reading.\n```json\n{"claims":[{"varga":"D10","scope":"natal","planet":"Mars","sign":"Libra","house":null}]}\n```'
    out = parse_claims(text)
    assert out["error"] is None and out["claims"][0]["varga"] == "D10"

def test_missing_block_is_an_error():
    assert parse_claims("No block here.")["error"] == "no claims block"

def test_malformed_json_is_an_error():
    assert parse_claims('CLAIMS:\n{"claims":[')["error"].startswith("invalid JSON")

def test_bad_claim_is_an_error():
    text = 'CLAIMS:\n{"claims":[{"varga":"D1","scope":"natal","planet":"Sun","sign":"Nope","house":11}]}'
    assert parse_claims(text)["error"].startswith("claim 1")
```

- [ ] **Step 2: Run and watch fail**

Run: `python -m pytest tests/test_structured_claims.py -q`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `parse_claims`**

Use the last `CLAIMS:` marker (case-insensitive), then the first balanced `{...}` after it; if no marker, use a fenced ` ```json ` block containing `"claims"`. Parse JSON, require a dict with a list `claims`, validate every field against the schema and `SIGNS`. Return `{"claims": [...], "error": None}` or `{"claims": [], "error": "..."}`. Error strings: `"no claims block"`, `"invalid JSON: ..."`, `"claim N: ..."`.

- [ ] **Step 4: Run the tests**

Run: `python -m pytest tests/test_structured_claims.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add tools/structured_claims.py tests/test_structured_claims.py
git commit -m "feat(evals): parse structured claims blocks"
```

---

### Task 3: Structured claim checker

**Files:**
- Modify: `tools/structured_claims.py`
- Modify: `tests/test_structured_claims.py`

**Interfaces:**
- Produces:
  - `claim_keys(claims: list[dict]) -> set[str]`
  - `check_structured_claims(claims: list[dict], chart: dict) -> dict` with `{"contradictions": list[str], "checked": int, "errors": list[str]}`.

- [ ] **Step 1: Write the failing tests**

```python
CHART = {
    "lagna": {"sign": "Aquarius", "d10_sign": "Aries"},
    "planets": {
        "Sun": {"sign": "Sagittarius", "house": 11, "d10_sign": "Cancer"},
        "Mars": {"sign": "Libra", "house": 9, "d9_sign": "Scorpio"},
    },
    "transit": {"planets": {"Saturn": {"sign": "Pisces"}}},
}

def test_d1_sign_and_house_check():
    out = check_structured_claims([
        {"varga": "D1", "scope": "natal", "planet": "Sun", "sign": "Sagittarius", "house": 11},
        {"varga": "D1", "scope": "natal", "planet": "Sun", "sign": "Leo", "house": 4},
    ], CHART)
    assert out["checked"] == 2
    assert out["contradictions"] == [
        "D1 Sun in Leo (chart: Sagittarius)",
        "D1 Sun in house 4 (chart: house 11)",
    ]

def test_d9_and_transit_scope():
    out = check_structured_claims([
        {"varga": "D9", "scope": "natal", "planet": "Mars", "sign": "Scorpio", "house": None},
        {"varga": "D1", "scope": "transit", "planet": "Saturn", "sign": "Pisces", "house": None},
    ], CHART)
    assert out["contradictions"] == [] and out["checked"] == 2

def test_varga_house_is_an_error():
    out = check_structured_claims([
        {"varga": "D10", "scope": "natal", "planet": "Sun", "sign": "Cancer", "house": 4},
    ], CHART)
    assert out["errors"] == ["D10 Sun: house is only valid for D1 natal"]

def test_missing_transit_data_is_an_error():
    out = check_structured_claims([
        {"varga": "D1", "scope": "transit", "planet": "Moon", "sign": "Aries", "house": None},
    ], CHART)
    assert out["errors"] == ["transit Moon: no transit data"]

def test_claim_keys_include_scope_and_varga():
    keys = claim_keys([
        {"varga": "D10", "scope": "natal", "planet": "Sun", "sign": "Cancer", "house": None},
    ])
    assert keys == {"natal:D10:Sun:Cancer"}
```

- [ ] **Step 2: Run and watch fail**

Run: `python -m pytest tests/test_structured_claims.py -q`
Expected: FAIL with `NameError: check_structured_claims`.

- [ ] **Step 3: Implement the checker**

Resolve planet data from `chart["transit"]["planets"]` for transit, else `chart["planets"]`/`chart["lagna"]`. Choose `d{n}_sign` for `Dn`, `sign` for `D1`. Canonicalize signs with `chart_claims.SIGNS`. House only when `varga == "D1" and scope == "natal" and house is not None`. Return contradictions as `f"{scope_label}{varga} {planet} in {sign} (chart: {expected})"` and house contradictions as `f"... in house {house} (chart: house {expected})"`. Missing data goes to `errors`, not `contradictions`.

- [ ] **Step 4: Run the tests**

Run: `python -m pytest tests/test_structured_claims.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add tools/structured_claims.py tests/test_structured_claims.py
git commit -m "feat(evals): check structured claims against the chart"
```

---

### Task 4: A1/A2 integration with fallback

**Files:**
- Modify: `tools/zero_human_screen.py` (`screen_item`, add `structured_claim_divergence`)
- Modify: `tests/test_zero_human_screen.py`

**Interfaces:**
- Consumes: `parse_claims`, `claim_keys`, `check_structured_claims`.
- Produces: `structured_claim_divergence(real_text, decoy_text, real_chart, decoy_chart, require_claims=True) -> dict` with the existing divergence keys plus `claims_status` (`ok|missing|malformed|fallback`) and `claims_error`.
- `screen_item(..., require_claims=False)` gets the new parameter.

- [ ] **Step 1: Write the failing tests**

```python
def test_structured_divergence_passes():
    chart = {"planets": {"Sun": {"sign": "Aries", "house": 1}}}
    decoy = {"planets": {"Sun": {"sign": "Leo", "house": 5}}}
    real = 'Reading.\nCLAIMS:\n{"claims":[{"varga":"D1","scope":"natal","planet":"Sun","sign":"Aries","house":1}]}'
    decoy_text = 'Reading.\nCLAIMS:\n{"claims":[{"varga":"D1","scope":"natal","planet":"Sun","sign":"Leo","house":5}]}'
    out = structured_claim_divergence(real, decoy_text, chart, decoy)
    assert out["claims_status"] == "ok"
    assert out["pass"] is True
    assert out["real_claims_checked"] == 1

def test_missing_block_fails_when_required():
    chart = {"planets": {"Sun": {"sign": "Aries", "house": 1}}}
    out = structured_claim_divergence("No block.", "No block.", chart, chart)
    assert out["claims_status"] == "missing"
    assert out["pass"] is False
    assert out["claims_error"] == "no claims block"

def test_fallback_allows_old_text():
    chart = {"planets": {"Sun": {"sign": "Aries", "degree": 10.0}}}
    out = structured_claim_divergence(
        "The Sun is at 10.0°.", "The Sun is at 10.0°.", chart, chart, require_claims=False
    )
    assert out["claims_status"] == "fallback"
    assert out["pass"] is False  # identical texts still fail A2
```

- [ ] **Step 2: Run and watch fail**

Run: `python -m pytest tests/test_zero_human_screen.py::test_structured_divergence_passes -q`
Expected: FAIL with `NameError`.

- [ ] **Step 3: Implement the integration**

`structured_claim_divergence` parses both texts. If either has an error and `require_claims` is true, return `pass=False`, `exercised=False`, `real_claims_checked=0`, `claims_status` `"missing"` or `"malformed"`, and the first error. If both parse, run `check_structured_claims`; compute `claim_keys`, Jaccard overlap, `exercised`, `fits_own_chart`, and the same return keys as `chart_text_divergence` plus `claims_status="ok"`. If `require_claims` is false and a block is missing, call `chart_text_divergence` and set `claims_status="fallback"`.

In `screen_item`, call `structured_claim_divergence(..., require_claims=require_claims)`, and add `a1["claims_status"]` / `a1["claims_error"]`; A1 pass is `not fabrications and claims_checked > 0 and not claims_error`.

- [ ] **Step 4: Run the tests**

Run: `python -m pytest tests/test_zero_human_screen.py -q`
Expected: PASS; existing tests use the fallback because the default is `False`.

- [ ] **Step 5: Commit**

```bash
git add tools/zero_human_screen.py tests/test_zero_human_screen.py
git commit -m "feat(evals): use structured claims in A1/A2 with fallback"
```

---

### Task 5: Report and CLI

**Files:**
- Modify: `tools/zero_human_screen.py` (`write_report`, `main`)
- Modify: `tests/test_zero_human_screen.py`

**Interfaces:**
- Produces: `main` loads `zero_human_doctrine.md` and passes `require_claims=True`; the report shows a `Block` status per item.

- [ ] **Step 1: Write the failing tests**

```python
def test_report_shows_missing_block(tmp_path):
    write_report({
        "items": [{"id": "x", "a1": {"pass": False, "claims_checked": 0,
                                     "claims_status": "missing", "claims_error": "no claims block",
                                     "exercised": False, "fabrications": []},
                   "a2": {"pass": False, "exercised": False, "claim_overlap": 1.0}}],
        "summary": {"a1": [0, 1], "a2": [0, 1], "a4": [0, 0], "tokens": 1},
    }, str(tmp_path))
    text = (tmp_path / "report.md").read_text()
    assert "| x | missing |" in text

def test_main_loads_zero_human_prompt(tmp_path, monkeypatch):
    import zero_human_screen as zhs
    seen = {}
    def fake_load(name):
        seen["name"] = name
        return "PROMPT"
    monkeypatch.setattr(zhs, "load_prompt", fake_load)
    monkeypatch.setattr(zhs, "ChatClient", lambda **k: None)
    monkeypatch.setattr(zhs, "screen_item", lambda *a, **k: {
        "a1": {"pass": True, "fabrications": [], "claims_checked": 1, "exercised": True,
               "claims_status": "ok", "claims_error": None},
        "a2": {"pass": True, "exercised": True, "claim_overlap": 0.0,
               "real_fabrications": [], "decoy_fabrications": []},
        "real_text": "", "decoy_text": "", "tokens": 1,
    })
    assert zhs.main(["--limit", "1", "--out", str(tmp_path)]) == 0
    assert seen["name"] == "zero_human_doctrine.md"
```

- [ ] **Step 2: Run and watch fail**

Run: `python -m pytest tests/test_zero_human_screen.py::test_report_shows_missing_block -q`
Expected: FAIL (no `Block` column).

- [ ] **Step 3: Implement**

Add a `Block` column between `Item` and `A1`; render `a1.get("claims_status", "—")`. Add a limits line: “A missing or malformed claims block is an A1 failure when the zero-human prompt is used.” In `main`, load `zero_human_doctrine.md` and pass `require_claims=True` to `screen_item`.

- [ ] **Step 4: Run the tests**

Run: `python -m pytest tests/test_zero_human_screen.py tests/test_zero_human_docs.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add tools/zero_human_screen.py tests/test_zero_human_screen.py
git commit -m "feat(evals): require the claims block in the zero-human CLI"
```

---

### Task 6: Validation run

**Files:**
- Create: `evals/zero-human/results/2026-11-29-structured-claims/` (run output)

- [ ] **Step 1: One-item smoke**

Run the zero-human CLI with `--limit 1`, `hy4-flash-free` @ max, no judge models, and the OpenCode key. Expected: report `Block = ok`, `Claims > 0`, A1 `pass`.

- [ ] **Step 2: Full A1/A2 run**

If the smoke parses, run all 20 items with the same settings to `evals/zero-human/results/2026-11-29-structured-claims/`. Expected: every item has a claims block; any `missing`/`malformed` is visible in the report.

- [ ] **Step 3: Record and commit**

Add a `NOTES.md` with parse rate, A1/A2 counts, and the claim-boundary sentence. Commit the results with the run config.

```bash
git add evals/zero-human/results/2026-11-29-structured-claims
git commit -m "docs(evals): record structured-claims validation run"
```

---

## Self-Review

- **Spec coverage:** prompt (Task 1), parser (2), checker (3), A1/A2 (4), report/CLI (5), validation (6).
- **Step scan:** every step is a test, a run, a minimal implementation, a run, or a commit.
- **Type consistency:** `parse_claims` returns `claims/error`; `check_structured_claims` returns `contradictions/checked/errors`; `structured_claim_divergence` returns the existing keys plus `claims_status/claims_error`.
- **Review Focus:** missing block (Task 4), Sanskrit signs (Task 3), varga house (3), transit without data (3), fallback only when allowed (4/5).
- **Proportion:** six tasks, one new module and focused edits; no task rewrites the v2 runner.

## Execution Handoff

Plan saved. Recommended: **native execution** — the tasks are tightly coupled through one new module and the existing screen, and the plan carries the interfaces. Say **go** and I’ll start Task 1; or choose subagent-driven if you want a fresh reviewer between tasks.
