import pathlib
import sys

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
