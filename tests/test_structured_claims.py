import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))

from structured_claims import check_structured_claims, claim_keys, parse_claims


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


def test_lagna_house_defaults_to_one():
    chart = {"lagna": {"sign": "Aquarius"}}
    out = check_structured_claims([
        {"varga": "D1", "scope": "natal", "planet": "Lagna", "sign": "Aquarius", "house": 1},
    ], chart)
    assert out["errors"] == [] and out["contradictions"] == []


def test_trailing_prose_after_block_is_ignored():
    text = (
        'Reading.\nCLAIMS:\n{"claims":[{"varga":"D1","scope":"natal",'
        '"planet":"Sun","sign":"Sagittarius","house":11}]}\n\n'
        "All claims: placements only, verified against the chart above."
    )
    out = parse_claims(text)
    assert out["error"] is None
    assert out["claims"][0]["planet"] == "Sun"


def test_d45_is_rejected():
    text = 'CLAIMS:\n{"claims":[{"varga":"D45","scope":"natal","planet":"Sun","sign":"Aries","house":1}]}'
    assert parse_claims(text)["error"].startswith("claim 1")


def test_transit_varga_must_be_d1():
    text = 'CLAIMS:\n{"claims":[{"varga":"D9","scope":"transit","planet":"Sun","sign":"Aries","house":null}]}'
    assert parse_claims(text)["error"].startswith("claim 1")


def test_transit_varga_direct_check_is_an_error():
    chart = {"transit": {"planets": {"Sun": {"sign": "Aries"}}}}
    out = check_structured_claims([
        {"varga": "D9", "scope": "transit", "planet": "Sun", "sign": "Aries", "house": None},
    ], chart)
    assert out["errors"] == ["transit D9 Sun: transit claims must use D1"]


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
