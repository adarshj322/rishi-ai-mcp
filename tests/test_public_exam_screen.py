import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))

from public_exam_screen import score_exam


def test_score_exam_marks_correct_and_wrong():
    questions = [
        {"id": "q1", "question": "2+2?", "options": {"A": "4", "B": "5"}, "answer": "A"},
        {"id": "q2", "question": "3+3?", "options": {"A": "5", "B": "6"}, "answer": "B"},
    ]

    class C:
        def complete(self, *a, **k):
            return {"text": "A", "output_tokens": 1, "input_tokens": 1, "latency_s": 0.0}

    result = score_exam(C(), questions, "m", 100)
    assert result["correct"] == 1 and result["n"] == 2 and result["accuracy"] == 0.5


def test_main_creates_out_directory(tmp_path, monkeypatch):
    import json

    import public_exam_screen as pes

    class FakeClient:
        def __init__(self, *a, **k):
            pass

        def complete(self, *a, **k):
            return {"text": "A", "output_tokens": 1, "input_tokens": 1, "latency_s": 0.0}

    monkeypatch.setattr(pes, "ChatClient", FakeClient)
    qpath = tmp_path / "q.jsonl"
    qpath.write_text(
        json.dumps({"id": "q1", "question": "2+2?", "options": {"A": "4", "B": "5"}, "answer": "A"}) + "\n"
    )
    out = tmp_path / "results" / "out.json"
    assert pes.main(["--questions", str(qpath), "--out", str(out)]) == 0 or out.exists()
    assert out.exists()


def test_score_exam_disables_reasoning_by_default():
    seen = {}

    class C:
        def complete(self, *a, **k):
            seen["reasoning"] = k.get("reasoning")
            return {"text": "A", "output_tokens": 1, "input_tokens": 1, "latency_s": 0.0}

    questions = [{"id": "q1", "question": "2+2?", "options": {"A": "4", "B": "5"}, "answer": "A"}]
    result = score_exam(C(), questions, "m", 100)
    assert seen["reasoning"] == "none"
    assert result["correct"] == 1


def test_main_passes_max_tokens(tmp_path, monkeypatch):
    import json

    import public_exam_screen as pes

    seen = {}

    class FakeClient:
        def __init__(self, *a, **k):
            pass

        def complete(self, *a, **k):
            seen["max_tokens"] = k.get("max_tokens")
            return {"text": "A", "output_tokens": 1, "input_tokens": 1, "latency_s": 0.0}

    monkeypatch.setattr(pes, "ChatClient", FakeClient)
    qpath = tmp_path / "q.jsonl"
    qpath.write_text(json.dumps({"id": "q1", "question": "2+2?", "options": {"A": "4", "B": "5"}, "answer": "A"}) + "\n")
    out = tmp_path / "out.json"
    pes.main(["--questions", str(qpath), "--out", str(out), "--max-tokens", "4096"])
    assert seen["max_tokens"] == 4096
