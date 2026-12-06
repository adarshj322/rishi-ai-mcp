# Dasha Claims Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an optional `dashas` array to the structured claims block and check lord/window against `chart["dashas"]`.

**Architecture:** Extend `parse_claims` and `check_structured_claims` in `tools/structured_claims.py`; pass the parsed dashas through `structured_claim_divergence`; add a `Dashas` report column; update the zero-human prompt.

**Tech Stack:** Python 3.10+, pytest, existing `dashaflow` chart JSON.

**Spec:** `docs/superpowers/specs/2026-12-06-dasha-claims-design.md`

## Global Constraints

- Do not modify `evals/prompts/doctrine_system.md`, `tools/eval_scoring.py`, or the v2 protocol.
- Dasha schema: `level` in `maha,antar,pratyantar,sukshma,prana`; `lord` Sun–Ketu; ISO dates; start ≤ end.
- `dashas` is optional; a block with placements only stays valid.
- A block with neither placements nor dashas is an error.
- Tests are offline; no network calls.
- Commit after every task.

## Review Focus

- A block with `claims: []` but valid dashas must be accepted.
- A dasha lord of `Lagna` must be rejected.
- A start date after the end date must be rejected.
- A chart missing `dashas[level]` must be an error, not a pass.
- A dasha-only reading must count as exercised in A1 and A2.

---

### Task 1: Parse the dashas array

**Files:**
- Modify: `tools/structured_claims.py`
- Modify: `tests/test_structured_claims.py`

**Interfaces:**
- `parse_claims(text) -> {"claims": list, "dashas": list, "error": str | None}`.

- [ ] **Step 1: Write the failing tests**

```python
def test_parse_dashas():
    text = 'CLAIMS:\n{"claims":[],"dashas":[{"level":"maha","lord":"Saturn","start":"2010-10-10","end":"2029-10-10"}]}'
    out = parse_claims(text)
    assert out["error"] is None
    assert out["dashas"][0]["level"] == "maha"
    assert out["claims"] == []

def test_dasha_bad_level():
    text = 'CLAIMS:\n{"claims":[],"dashas":[{"level":"maha","lord":"Lagna","start":"2010-10-10","end":"2029-10-10"}]}'
    assert parse_claims(text)["error"].startswith("dasha 1")

def test_dasha_bad_date():
    text = 'CLAIMS:\n{"claims":[],"dashas":[{"level":"maha","lord":"Saturn","start":"2029-10-10","end":"2010-10-10"}]}'
    assert parse_claims(text)["error"].startswith("dasha 1")

def test_both_empty_is_an_error():
    assert parse_claims('CLAIMS:\n{"claims":[],"dashas":[]}')["error"] == "claims and dashas are both empty"
```

- [ ] **Step 2: Run and watch fail**

Run: `python -m pytest tests/test_structured_claims.py -q`
Expected: FAIL.

- [ ] **Step 3: Implement**

In `parse_claims`, read `payload.get("dashas", [])`; validate each entry with `level` in the set, `lord` in Sun–Ketu, `start`/`end` parsed by `datetime.date.fromisoformat`, `start <= end`. Normalize `level` lowercase, `lord` canonical. Allow empty `claims` when `dashas` is non-empty; error `"claims and dashas are both empty"` when both are empty. Return `dashas` in the result and in every error return (empty list).

- [ ] **Step 4: Run the tests**

Run: `python -m pytest tests/test_structured_claims.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add tools/structured_claims.py tests/test_structured_claims.py
git commit -m "feat(evals): parse dasha claims"
```

---

### Task 2: Check dasha lord and window

**Files:**
- Modify: `tools/structured_claims.py`
- Modify: `tests/test_structured_claims.py`

**Interfaces:**
- `check_structured_claims(claims, chart, dashas=None) -> {"contradictions", "checked", "errors", "dashas_checked"}`.
- `claim_keys(claims, dashas=None) -> set[str]`.

- [ ] **Step 1: Write the failing tests**

```python
def test_dasha_match():
    chart = {"dashas": {"maha": {"planet": "Saturn", "start": "2010-10-10", "end": "2029-10-10"}}}
    out = check_structured_claims([], chart, [{"level": "maha", "lord": "Saturn",
                                               "start": "2010-10-10", "end": "2029-10-10"}])
    assert out["contradictions"] == [] and out["dashas_checked"] == 1

def test_dasha_lord_mismatch():
    chart = {"dashas": {"maha": {"planet": "Saturn", "start": "2010-10-10", "end": "2029-10-10"}}}
    out = check_structured_claims([], chart, [{"level": "maha", "lord": "Sun",
                                               "start": "2010-10-10", "end": "2029-10-10"}])
    assert out["contradictions"] == ["dasha maha Sun (chart: Saturn)"]

def test_dasha_window_mismatch():
    chart = {"dashas": {"antar": {"planet": "Rahu", "start": "2024-05-22", "end": "2027-03-29"}}}
    out = check_structured_claims([], chart, [{"level": "antar", "lord": "Rahu",
                                               "start": "2024-01-01", "end": "2025-01-01"}])
    assert out["contradictions"] == [
        "dasha antar window 2024-01-01..2025-01-01 (chart: 2024-05-22..2027-03-29)"
    ]

def test_dasha_missing_data_is_an_error():
    out = check_structured_claims([], {}, [{"level": "maha", "lord": "Saturn",
                                            "start": "2010-10-10", "end": "2029-10-10"}])
    assert out["errors"] == ["dasha maha: no maha data"]

def test_claim_keys_include_dashas():
    keys = claim_keys([], [{"level": "maha", "lord": "Saturn",
                            "start": "2010-10-10", "end": "2029-10-10"}])
    assert keys == {"dasha:maha:Saturn:2010-10-10..2029-10-10"}
```

- [ ] **Step 2: Run and watch fail**

Run: `python -m pytest tests/test_structured_claims.py -q`
Expected: FAIL.

- [ ] **Step 3: Implement**

For each dasha: get `chart["dashas"][level]`; missing → error `f"dasha {level}: no {level} data"`. Compare `planet` and `start`/`end`; append contradictions exactly as above; increment `dashas_checked` once. `claim_keys` adds `dasha:<level>:<lord>:<start>..<end>` for each.

- [ ] **Step 4: Run the tests**

Run: `python -m pytest tests/test_structured_claims.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add tools/structured_claims.py tests/test_structured_claims.py
git commit -m "feat(evals): check dasha claims"
```

---

### Task 3: A1/A2 integration

**Files:**
- Modify: `tools/zero_human_screen.py`
- Modify: `tests/test_zero_human_screen.py`

**Interfaces:**
- `structured_claim_divergence` passes parsed dashas to the checker and key builder; A1 adds `dashas_checked`; `real_claims_checked` includes dasha checks; exercised is true when placements or dashas exist.

- [ ] **Step 1: Write the failing test**

```python
def test_structured_divergence_counts_dashas():
    chart = {"dashas": {"maha": {"planet": "Saturn", "start": "2010-10-10", "end": "2029-10-10"}}}
    real = 'CLAIMS:\n{"claims":[],"dashas":[{"level":"maha","lord":"Saturn","start":"2010-10-10","end":"2029-10-10"}]}'
    decoy = 'CLAIMS:\n{"claims":[],"dashas":[{"level":"maha","lord":"Sun","start":"2010-10-10","end":"2029-10-10"}]}'
    out = structured_claim_divergence(real, decoy, chart, chart)
    assert out["claims_status"] == "ok"
    assert out["real_claims_checked"] == 1
    assert out["exercised"] is True
```

- [ ] **Step 2: Run and watch fail**

Run: `python -m pytest tests/test_zero_human_screen.py::test_structured_divergence_counts_dashas -q`
Expected: FAIL.

- [ ] **Step 3: Implement**

Pass `real["dashas"]`/`decoy["dashas"]` into `check_structured_claims` and `claim_keys`. Set `real_claims_checked = real_check["checked"]`, `dashas_checked = real_check["dashas_checked"]`, `exercised = bool(real_keys) and bool(decoy_keys)` (keys include dashas). Add `dashas_checked` to the `a1` dict in `screen_item`; A1 pass already requires `claims_checked > 0`.

- [ ] **Step 4: Run the tests**

Run: `python -m pytest tests/test_zero_human_screen.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add tools/zero_human_screen.py tests/test_zero_human_screen.py
git commit -m "feat(evals): check dasha claims in A1/A2"
```

---

### Task 4: Prompt and report

**Files:**
- Modify: `evals/prompts/zero_human_doctrine.md`
- Modify: `tools/zero_human_screen.py` (`write_report`)
- Modify: `tests/test_zero_human_docs.py`
- Modify: `tests/test_zero_human_screen.py`

- [ ] **Step 1: Write the failing tests**

```python
def test_prompt_mentions_dashas():
    root = pathlib.Path(__file__).resolve().parents[1]
    text = (root / "evals" / "prompts" / "zero_human_doctrine.md").read_text()
    assert '"dashas"' in text
    assert "pratyantar" in text

def test_report_shows_dasha_count(tmp_path):
    from zero_human_screen import write_report
    write_report({
        "items": [{"id": "x", "a1": {"pass": True, "claims_checked": 1, "dashas_checked": 1,
                                     "claims_status": "ok", "exercised": True, "fabrications": []},
                   "a2": {"pass": True, "exercised": True, "claim_overlap": 0.0}}],
        "summary": {"a1": [1, 1], "a2": [1, 1], "a4": [0, 0], "tokens": 1},
    }, str(tmp_path))
    assert "| x | ok | pass | 1 | 1 |" in (tmp_path / "report.md").read_text()
```

- [ ] **Step 2: Run and watch fail**

Run: `python -m pytest tests/test_zero_human_docs.py::test_prompt_mentions_dashas tests/test_zero_human_screen.py::test_report_shows_dasha_count -q`
Expected: FAIL.

- [ ] **Step 3: Implement**

Prompt: add the `dashas` example and the five levels; say it is optional and placements remain required only if dashas are absent. Report: add a `Dashas` column after `Claims`; render `a1.get("dashas_checked", 0)`. Limits: “Dasha checks compare lord and window only; no interpretation.”

- [ ] **Step 4: Run the tests**

Run: `python -m pytest tests/test_zero_human_docs.py tests/test_zero_human_screen.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add evals/prompts/zero_human_doctrine.md tools/zero_human_screen.py tests/
git commit -m "docs(evals): require and report dasha claims"
```

---

### Task 5: Validation run

**Files:**
- Create: `evals/zero-human/results/2026-12-06-dasha-claims/` (run output)

- [ ] **Step 1: One-item smoke**

Run the zero-human CLI with `--limit 1`, `hy4-flash-free` @ max, no judges. Expected: block `ok`, `Dashas > 0`, A1 pass.

- [ ] **Step 2: Full A1/A2 run**

If the smoke parses, run all 20 items to `evals/zero-human/results/2026-12-06-dasha-claims/`. Expected: every item has a block; any missing/malformed/error is visible.

- [ ] **Step 3: Record and commit**

Add `NOTES.md` with parse rate, A1/A2 counts, dasha counts, and the claim boundary. Commit the results.

```bash
git add evals/zero-human/results/2026-12-06-dasha-claims
git commit -m "docs(evals): record dasha-claims validation run"
```

---

## Self-Review

- **Spec coverage:** parser (1), checker (2), A1/A2 (3), prompt/report (4), validation (5).
- **Type consistency:** `parse_claims` returns `dashas`; `check_structured_claims` accepts `dashas` and returns `dashas_checked`; `claim_keys` accepts `dashas`.
- **Review Focus:** empty claims + dashas (1), Lagna lord (1), start > end (1), missing chart level (2), dasha-only exercised (3).
- **Proportion:** five tasks, one module extended, no v2 changes.

## Execution Handoff

Plan saved. Native execution, continuing the established workflow. Start Task 1.
