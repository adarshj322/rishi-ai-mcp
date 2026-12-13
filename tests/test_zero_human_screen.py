import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))

from zero_human_screen import (
    chart_text_divergence,
    judge_consistency,
    shift_birth,
    structured_claim_divergence,
)

LEDGER = {"clauses": [{"text": "cite the 10th lord", "mechanical": True}], "required_grounds": ["10th lord"]}
CHART = {"lagna": {"sign": "Aries", "degree": 10.0}}


class FakeJudgeClient:
    def __init__(self, payloads):
        self.payloads = list(payloads)
        self.calls = []

    def complete(self, system, user, model, temperature, max_tokens, seed=7, reasoning=None):
        self.calls.append({"model": model, "reasoning": reasoning})
        return {
            "text": self.payloads.pop(0),
            "output_tokens": 50,
            "input_tokens": 100,
            "latency_s": 0.01,
        }


def _judge_json(overall):
    return json.dumps(
        {
            "clauses": [
                {"clause": "cite the 10th lord", "verdict": "pass", "evidence": "10th lord", "reason": "cited"}
            ],
            "overall": overall,
        }
    )


def test_a1_flags_fabricated_degree():
    chart = {"planets": {"Sun": {"degree": 10.0}}}
    result = chart_text_divergence("The Sun is at 99.99°.", "The Sun is at 10.0°.", chart)
    assert result["real_fabrications"] == ["99.99°"]


def test_a2_fails_identical_texts():
    chart = {"planets": {"Sun": {"degree": 10.0}}}
    text = "The Sun is at 10.0°."
    result = chart_text_divergence(text, text, chart)
    assert result["claim_overlap"] == 1.0
    assert result["pass"] is False


def test_a2_passes_when_decoy_diverges():
    chart = {"planets": {"Sun": {"degree": 10.0}}}
    result = chart_text_divergence(
        "Sun 10.0°, Moon 20.0°, Mars 30.0°.",
        "Sun 22.0°, Moon 21.0°, Mars 31.0°.", chart
    )
    assert result["pass"] is True


def test_shift_birth_changes_time():
    assert (
        shift_birth(
            {"dob": "2000-01-01", "time": "04:20", "lat": 0, "lon": 0, "tz": "UTC"}
        )["time"]
        == "16:20"
    )


def test_judge_consistency_perfect():
    client = FakeJudgeClient([_judge_json("pass")] * 12)
    result = judge_consistency(
        client, {"id": "x", "prompt": "q"}, LEDGER, CHART, "answer", ["m1", "m2"], 3
    )
    assert result["pairwise_agreement"] == 1.0
    assert result["judge_errors"] == 0
    assert result["pass"] is True


def test_judge_consistency_flags_split():
    client = FakeJudgeClient([_judge_json("pass"), _judge_json("fail")] * 6)
    result = judge_consistency(
        client, {"id": "x", "prompt": "q"}, LEDGER, CHART, "answer", ["m1", "m2"], 3
    )
    assert result["pairwise_agreement"] < 0.8
    assert result["pass"] is False


def test_report_keeps_boundary_and_never_says_validated(tmp_path):
    from zero_human_screen import write_report

    write_report(
        {"items": [], "summary": {"a1": [0, 0], "a2": [0, 0], "a4": [0, 0]}},
        str(tmp_path),
    )
    text = (tmp_path / "report.md").read_text()
    assert "not validated against expert judgment" in text
    assert "validated" not in text.lower().replace("not validated", "")


def test_a2_fails_when_decoy_makes_no_claims():
    chart = {"planets": {"Sun": {"degree": 10.0}}}
    result = chart_text_divergence("The Sun is at 10.0°.", "Career will be good.", chart)
    assert result["pass"] is False


def test_a2_fails_when_decoy_contradicts_its_own_chart():
    real_chart = {"planets": {"Sun": {"degree": 10.0}}}
    decoy_chart = {"planets": {"Mars": {"degree": 40.0}}}
    result = chart_text_divergence(
        "The Sun is at 10.0°.", "Mars is at 99.0°.", real_chart, decoy_chart
    )
    assert result["pass"] is False


def test_a2_passes_when_decoy_fits_its_own_chart():
    real_chart = {"planets": {"Sun": {"degree": 10.0}, "Moon": {"degree": 20.0}, "Mars": {"degree": 30.0}}}
    decoy_chart = {"planets": {"Mars": {"degree": 40.0}, "Moon": {"degree": 41.0}, "Venus": {"degree": 42.0}}}
    result = chart_text_divergence(
        "Sun 10.0°, Moon 20.0°, Mars 30.0°.",
        "Mars 40.0°, Moon 41.0°, Venus 42.0°.", real_chart, decoy_chart
    )
    assert result["pass"] is True


def test_cast_decoy_keeps_transit():
    import zero_human_screen as zhs

    item = {
        "birth": {
            "dob": "1953-12-17",
            "time": "19:13",
            "lat": 34.052,
            "lon": -118.243,
            "tz": "UTC",
        },
        "transit_date": "2026-01-01",
    }
    assert "transit" in zhs.cast_decoy(item)


LEDGER2 = {
    "clauses": [
        {"text": "cite the 10th lord", "mechanical": True},
        {"text": "cite the dasha", "mechanical": True},
    ],
    "required_grounds": [],
}


def _judge_json2(overall, verdicts):
    clauses = ["cite the 10th lord", "cite the dasha"]
    return json.dumps(
        {
            "clauses": [
                {"clause": text, "verdict": verdict, "evidence": "", "reason": ""}
                for text, verdict in zip(clauses, verdicts, strict=False)
            ],
            "overall": overall,
        }
    )


def test_judge_consistency_reports_clause_agreement():
    client = FakeJudgeClient(
        [_judge_json2("fail", ["fail", "pass"]), _judge_json2("fail", ["pass", "fail"])]
    )
    result = judge_consistency(
        client, {"id": "x", "prompt": "q"}, LEDGER2, CHART, "answer", ["m1"], 2
    )
    assert result["pairwise_agreement"] == 1.0
    assert result["clause_agreement"] == 0.0


def test_report_records_provenance(tmp_path):
    from zero_human_screen import write_report

    write_report(
        {
            "items": [],
            "summary": {"a1": [0, 0], "a2": [0, 0], "a4": [0, 0], "tokens": 123},
            "config": {
                "transport": "opencode-go",
                "arm_model": "arm-x",
                "judge_models": ["judge-y", "judge-z"],
                "trials": 3,
                "budget": 700,
                "items": "grounding.jsonl",
                "generated_at": "2026-11-20T00:00:00Z",
            },
        },
        str(tmp_path),
    )
    text = (tmp_path / "report.md").read_text()
    assert "opencode-go" in text
    assert "arm-x" in text
    assert "judge-y" in text and "judge-z" in text
    assert "123" in text


def test_screen_item_marks_zero_claim_a1_not_exercised():
    import zero_human_screen as zhs

    class Fake:
        def complete(self, *a, **k):
            return {
                "text": "Career will be good.",
                "output_tokens": 1,
                "input_tokens": 1,
                "latency_s": 0.0,
            }

    item = {
        "id": "x",
        "prompt": "q",
        "birth": {
            "dob": "1953-12-17",
            "time": "19:13",
            "lat": 34.052,
            "lon": -118.243,
            "tz": "UTC",
        },
    }
    result = zhs.screen_item(item, {"clauses": [], "required_grounds": []}, Fake(), "doctrine", "m", 100)
    assert result["a1"]["claims_checked"] == 0
    assert result["a1"]["pass"] is False
    assert result["a1"]["exercised"] is False


def test_main_offline_uses_ledger_items(tmp_path, monkeypatch):
    import zero_human_screen as zhs

    class FakeClient:
        def __init__(self, *a, **k):
            pass

        def complete(self, *a, **k):
            return {
                "text": "Career will be good.",
                "output_tokens": 1,
                "input_tokens": 1,
                "latency_s": 0.0,
            }

    monkeypatch.setattr(zhs, "ChatClient", FakeClient)
    assert zhs.main(["--limit", "1", "--out", str(tmp_path)]) == 0
    report = (tmp_path / "report.md").read_text()
    assert "A1 chart-fact" in report


def test_judge_consistency_passes_per_model_reasoning():
    client = FakeJudgeClient([_judge_json("pass")] * 4)
    judge_consistency(
        client,
        {"id": "x", "prompt": "q"},
        LEDGER,
        CHART,
        "answer",
        ["m1", "m2"],
        1,
        judge_reasoning={"m1": "max", "m2": "xhigh"},
    )
    assert [(c["model"], c["reasoning"]) for c in client.calls] == [
        ("m1", "max"),
        ("m2", "xhigh"),
    ]


def test_parse_judge_models():
    from zero_human_screen import parse_judge_models

    models, efforts = parse_judge_models("a:max,b:xhigh,c")
    assert models == ["a", "b", "c"]
    assert efforts == {"a": "max", "b": "xhigh"}


def test_main_writes_partial_and_resumes(tmp_path, monkeypatch):
    import zero_human_screen as zhs

    class FlakyClient:
        calls = 0

        def __init__(self, *a, **k):
            pass

        def complete(self, *a, **k):
            type(self).calls += 1
            if type(self).calls >= 7:
                raise RuntimeError("boom")
            return {
                "text": "Career will be good.",
                "output_tokens": 1,
                "input_tokens": 1,
                "latency_s": 0.0,
            }

    monkeypatch.setattr(zhs, "ChatClient", FlakyClient)
    with pytest.raises(RuntimeError):
        zhs.main(["--limit", "2", "--out", str(tmp_path)])

    partial = json.loads((tmp_path / "partial.json").read_text())
    assert [item["id"] for item in partial["items"]] == ["v2-g-01"]

    class GoodClient:
        calls = 0

        def __init__(self, *a, **k):
            pass

        def complete(self, *a, **k):
            type(self).calls += 1
            return {
                "text": "Career will be good.",
                "output_tokens": 1,
                "input_tokens": 1,
                "latency_s": 0.0,
            }

    monkeypatch.setattr(zhs, "ChatClient", GoodClient)
    assert zhs.main(["--limit", "2", "--out", str(tmp_path), "--resume"]) == 0
    final = json.loads((tmp_path / "results.json").read_text())
    assert [item["id"] for item in final["items"]] == ["v2-g-01", "v2-g-02"]
    assert GoodClient.calls == 6
    assert not (tmp_path / "partial.json").exists()


def test_report_marks_unexercised_a2(tmp_path):
    from zero_human_screen import write_report

    write_report(
        {
            "items": [
                {
                    "id": "x",
                    "a1": {"pass": False, "claims_checked": 0, "exercised": False, "fabrications": []},
                    "a2": {"pass": False, "exercised": False, "claim_overlap": 1.0},
                }
            ],
            "summary": {"a1": [0, 1], "a2": [0, 1], "a4": [0, 0], "tokens": 1},
        },
        str(tmp_path),
    )
    text = (tmp_path / "report.md").read_text()
    assert "not exercised" in text
    assert "A1 exercised: 0/1; A2 exercised: 0/1" in text


def test_a2_exercises_sign_claims():
    real_chart = {"planets": {"Sun": {"sign": "Aries", "degree": 10.0}}}
    decoy_chart = {"planets": {"Sun": {"sign": "Leo", "degree": 10.0}}}
    result = chart_text_divergence(
        "The Sun is in Aries. The Moon is in Taurus. Mars is in Gemini.",
        "The Sun is in Leo. The Moon is in Virgo. Mars is in Libra.",
        real_chart, decoy_chart
    )
    assert result["exercised"] is True
    assert result["real_fabrications"] == []
    assert result["pass"] is True


def test_a2_fails_when_decoy_repeats_real_sign_claim():
    real_chart = {"planets": {"Sun": {"sign": "Aries", "degree": 10.0}}}
    decoy_chart = {"planets": {"Sun": {"sign": "Leo", "degree": 10.0}}}
    result = chart_text_divergence(
        "The Sun is in Aries.", "The Sun is in Aries.", real_chart, decoy_chart
    )
    assert result["pass"] is False


def test_a1_flags_sign_contradiction():
    real_chart = {"planets": {"Sun": {"sign": "Aries", "degree": 10.0}}}
    decoy_chart = {"planets": {"Sun": {"sign": "Leo", "degree": 10.0}}}
    result = chart_text_divergence(
        "The Sun is in Leo.", "The Sun is in Aries.", real_chart, decoy_chart
    )
    assert result["real_fabrications"] == ["Sun in Leo (chart: Aries)"]
    assert result["real_claims_checked"] == 1


def test_shift_birth_crosses_midnight():
    result = shift_birth(
        {"dob": "2000-01-01", "time": "19:13", "lat": 0, "lon": 0, "tz": "UTC"}
    )
    assert result["dob"] == "2000-01-02"
    assert result["time"] == "07:13"


def test_cast_decoy_moves_transit_date():
    import zero_human_screen as zhs

    item = {
        "birth": {
            "dob": "1953-12-17",
            "time": "19:13",
            "lat": 34.052,
            "lon": -118.243,
            "tz": "UTC",
        },
        "transit_date": "2026-01-01",
    }
    assert zhs.cast_decoy(item)["transit"]["transit_date"] == "2026-01-16"


def test_structured_divergence_passes():
    chart = {"planets": {"Sun": {"sign": "Aries", "house": 1}, "Moon": {"sign": "Taurus", "house": 2}, "Mars": {"sign": "Gemini", "house": 3}}}
    decoy = {"planets": {"Sun": {"sign": "Leo", "house": 5}, "Moon": {"sign": "Virgo", "house": 6}, "Mars": {"sign": "Libra", "house": 7}}}
    real = 'Reading.\nCLAIMS:\n{"claims":[{"varga":"D1","scope":"natal","planet":"Sun","sign":"Aries","house":1},{"varga":"D1","scope":"natal","planet":"Moon","sign":"Taurus","house":2},{"varga":"D1","scope":"natal","planet":"Mars","sign":"Gemini","house":3}]}'
    decoy_text = 'Reading.\nCLAIMS:\n{"claims":[{"varga":"D1","scope":"natal","planet":"Sun","sign":"Leo","house":5},{"varga":"D1","scope":"natal","planet":"Moon","sign":"Virgo","house":6},{"varga":"D1","scope":"natal","planet":"Mars","sign":"Libra","house":7}]}'
    out = structured_claim_divergence(real, decoy_text, chart, decoy)
    assert out["claims_status"] == "ok"
    assert out["pass"] is True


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
    assert out["pass"] is False


def test_report_shows_missing_block(tmp_path):
    from zero_human_screen import write_report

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

    def fake_screen(*a, **k):
        seen["require_claims"] = k.get("require_claims")
        return {
            "a1": {"pass": True, "fabrications": [], "claims_checked": 1,
                   "exercised": True, "claims_status": "ok", "claims_error": None},
            "a2": {"pass": True, "exercised": True, "claim_overlap": 0.0,
                   "real_fabrications": [], "decoy_fabrications": []},
            "real_text": "", "decoy_text": "", "tokens": 1,
        }

    monkeypatch.setattr(zhs, "load_prompt", fake_load)
    monkeypatch.setattr(zhs, "ChatClient", lambda **k: None)
    monkeypatch.setattr(zhs, "screen_item", fake_screen)
    assert zhs.main(["--limit", "1", "--out", str(tmp_path)]) == 0
    assert seen["name"] == "zero_human_doctrine.md"
    assert seen["require_claims"] is True


def test_report_shows_claim_errors(tmp_path):
    from zero_human_screen import write_report

    write_report({
        "items": [{"id": "x", "a1": {"pass": False, "claims_checked": 0,
                                     "claims_status": "ok", "claims_error": None,
                                     "claim_errors": ["D45 Sun: no D45 sign in chart"],
                                     "exercised": False, "fabrications": []},
                   "a2": {"pass": False, "exercised": False, "claim_overlap": 1.0}}],
        "summary": {"a1": [0, 1], "a2": [0, 1], "a4": [0, 0], "tokens": 1},
    }, str(tmp_path))
    text = (tmp_path / "report.md").read_text()
    assert "| x | ok | fail |" in text
    assert "D45 Sun: no D45 sign in chart" in text


def test_structured_divergence_counts_dashas():
    chart = {"dashas": {"maha": {"planet": "Saturn", "start": "2010-10-10", "end": "2029-10-10"}, "antar": {"planet": "Rahu", "start": "2024-05-22", "end": "2027-03-29"}, "pratyantar": {"planet": "Moon", "start": "2026-11-02", "end": "2027-01-28"}}}
    real = 'CLAIMS:\n{"claims":[],"dashas":[{"level":"maha","lord":"Saturn","start":"2010-10-10","end":"2029-10-10"},{"level":"antar","lord":"Rahu","start":"2024-05-22","end":"2027-03-29"},{"level":"pratyantar","lord":"Moon","start":"2026-11-02","end":"2027-01-28"}]}'
    decoy = 'CLAIMS:\n{"claims":[],"dashas":[{"level":"maha","lord":"Sun","start":"2010-10-10","end":"2029-10-10"},{"level":"antar","lord":"Mercury","start":"2024-05-22","end":"2027-03-29"},{"level":"pratyantar","lord":"Venus","start":"2026-11-02","end":"2027-01-28"}]}'
    out = structured_claim_divergence(real, decoy, chart, chart)
    assert out["claims_status"] == "ok"
    assert out["real_claims_checked"] == 3
    assert out["exercised"] is True


def test_report_shows_dasha_count(tmp_path):
    from zero_human_screen import write_report

    write_report({
        "items": [{"id": "x", "a1": {"pass": True, "claims_checked": 1, "dashas_checked": 1,
                                     "claims_status": "ok", "exercised": True, "fabrications": []},
                   "a2": {"pass": True, "exercised": True, "claim_overlap": 0.0}}],
        "summary": {"a1": [1, 1], "a2": [1, 1], "a4": [0, 0], "tokens": 1},
    }, str(tmp_path))
    assert "| x | ok | pass | 1 | 1 |" in (tmp_path / "report.md").read_text()


def test_report_limit_states_current_dasha_window(tmp_path):
    from zero_human_screen import write_report

    write_report({"items": [], "summary": {"a1": [0, 0], "a2": [0, 0], "a4": [0, 0]}}, str(tmp_path))
    assert "currently running Vimshottari" in (tmp_path / "report.md").read_text()


def test_precompute_chart_threads_query_date(monkeypatch):
    import dashaflow
    from eval_runner import precompute_chart

    seen = {}

    def fake_cast(*args, **kwargs):
        seen.update(kwargs)
        return {}

    monkeypatch.setattr(dashaflow, "cast_chart", fake_cast)
    item = {"birth": {"dob": "2000-01-01", "time": "04:20", "lat": 0, "lon": 0, "tz": "UTC"}}
    precompute_chart(item, query_date="2026-11-21")
    assert seen["query_date"] == "2026-11-21"


def test_cast_decoy_threads_query_date(monkeypatch):
    import zero_human_screen as zhs

    seen = {}

    def fake_precompute(item, query_date=None):
        seen["query_date"] = query_date
        return {}

    monkeypatch.setattr(zhs, "precompute_chart", fake_precompute)
    item = {"birth": {"dob": "2000-01-01", "time": "04:20", "lat": 0, "lon": 0, "tz": "UTC"}}
    zhs.cast_decoy(item, query_date="2026-11-21")
    assert seen["query_date"] == "2026-11-21"


def test_main_records_query_date(tmp_path, monkeypatch):
    import zero_human_screen as zhs

    seen = {}

    def fake_screen(*a, **k):
        seen["query_date"] = k.get("query_date")
        return {
            "a1": {"pass": True, "fabrications": [], "claims_checked": 1,
                   "exercised": True, "claims_status": "ok", "claims_error": None},
            "a2": {"pass": True, "exercised": True, "claim_overlap": 0.0,
                   "real_fabrications": [], "decoy_fabrications": []},
            "real_text": "", "decoy_text": "", "tokens": 1,
        }

    monkeypatch.setattr(zhs, "ChatClient", lambda **k: None)
    monkeypatch.setattr(zhs, "screen_item", fake_screen)
    assert zhs.main(["--limit", "1", "--out", str(tmp_path),
                     "--query-date", "2026-11-21"]) == 0
    assert seen["query_date"] == "2026-11-21"
    payload = json.loads((tmp_path / "results.json").read_text())
    assert payload["config"]["query_date"] == "2026-11-21"


def test_structured_divergence_skips_tiny_claim_sets():
    chart = {"planets": {"Sun": {"sign": "Aries", "house": 1}}}
    real = 'CLAIMS:\n{"claims":[{"varga":"D1","scope":"natal","planet":"Sun","sign":"Aries","house":1},{"varga":"D1","scope":"natal","planet":"Moon","sign":"Taurus","house":2}]}'
    decoy = 'CLAIMS:\n{"claims":[{"varga":"D1","scope":"natal","planet":"Sun","sign":"Aries","house":1},{"varga":"D1","scope":"natal","planet":"Moon","sign":"Gemini","house":3}]}'
    out = structured_claim_divergence(real, decoy, chart, chart)
    assert out["exercised"] is False


def test_regex_divergence_skips_tiny_claim_sets():
    chart = {"planets": {"Sun": {"degree": 10.0}, "Moon": {"degree": 20.0}}}
    out = chart_text_divergence(
        "Sun 10.0°, Moon 20.0°.", "Sun 10.0°, Moon 21.0°.", chart, chart
    )
    assert out["exercised"] is False
