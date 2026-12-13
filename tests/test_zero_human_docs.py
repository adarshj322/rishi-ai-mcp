import pathlib


def test_zero_human_boundary_and_inventory():
    root = pathlib.Path(__file__).resolve().parents[1]
    readme = (root / "evals" / "zero-human" / "README.md").read_text()
    assert "chart-grounded, rule-faithful, internally consistent — not validated against expert judgment" in readme
    assert "A1" in readme and "A2" in readme and "A4" in readme
    resources = (root / "evals" / "zero-human" / "public_resources.md").read_text()
    for name in ("OurNakshatra", "Jyotish-LLM", "BaziQA", "CUET-PG", "BPHS"):
        assert name in resources
    assert "not validated" in readme


def test_zero_human_prompt_requires_claims_block():
    root = pathlib.Path(__file__).resolve().parents[1]
    text = (root / "evals" / "prompts" / "zero_human_doctrine.md").read_text()
    assert "CLAIMS:" in text
    for field in ("varga", "scope", "planet", "sign", "house"):
        assert field in text
    assert "D10" in text
    assert "placement" in text.lower()
    assert "Do not put dasha" in " ".join(text.split())


def test_prompt_mentions_dashas():
    root = pathlib.Path(__file__).resolve().parents[1]
    text = (root / "evals" / "prompts" / "zero_human_doctrine.md").read_text()
    assert '"dashas"' in text
    assert "pratyantar" in text
    assert "Vimshottari" in text
    assert "D2 lagna" in text


def test_prompt_restricts_dashas_to_current_window():
    root = pathlib.Path(__file__).resolve().parents[1]
    text = (root / "evals" / "prompts" / "zero_human_doctrine.md").read_text()
    assert "currently running" in text.lower()


def test_prompt_has_worked_varga_example():
    root = pathlib.Path(__file__).resolve().parents[1]
    text = (root / "evals" / "prompts" / "zero_human_doctrine.md").read_text()
    assert '"varga":"D2"' in text
    assert '"planet":"Lagna"' in text
    assert "D1 Lagna" in text
