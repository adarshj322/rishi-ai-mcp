"""Parse the required CLAIMS block from a zero-human reading."""

import datetime
import json
import re

from chart_claims import SIGNS

VARGA_RE = re.compile(r"^D(1|2|3|4|7|9|10|12|16|20|24|27|30|40|60)$", re.I)
PLANETS = {
    "sun": "Sun", "moon": "Moon", "mars": "Mars", "mercury": "Mercury",
    "jupiter": "Jupiter", "venus": "Venus", "saturn": "Saturn",
    "rahu": "Rahu", "ketu": "Ketu", "lagna": "Lagna", "ascendant": "Lagna",
}
DASHA_LEVELS = {"maha", "antar", "pratyantar", "sukshma", "prana"}
DASHA_LORDS = {"Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"}
MARKER_RE = re.compile(r"CLAIMS\s*:", re.I)
FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.S | re.I)


def _balanced(text, start):
    depth = 0
    in_string = False
    escaped = False
    for index in range(start, len(text)):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[start: index + 1]
    return None


def _raw_block(text):
    starts = [match.end() for match in MARKER_RE.finditer(text)]
    for start in reversed(starts):
        brace = text.find("{", start)
        if brace == -1:
            continue
        block = _balanced(text, brace)
        candidate = block or text[brace:].strip()
        if '"claims"' in candidate:
            return candidate, None
    for match in reversed(list(FENCE_RE.finditer(text))):
        if '"claims"' in match.group(1):
            return match.group(1), None
    return None, "no claims block"


def _validate_claim(index, claim):
    if not isinstance(claim, dict):
        return None, f"claim {index}: not an object"
    varga = claim.get("varga")
    if not isinstance(varga, str) or not VARGA_RE.match(varga.strip()):
        return None, f"claim {index}: invalid varga"
    scope = claim.get("scope")
    if not isinstance(scope, str) or scope.strip().lower() not in ("natal", "transit"):
        return None, f"claim {index}: invalid scope"
    if scope.strip().lower() == "transit" and varga.strip().upper() != "D1":
        return None, f"claim {index}: transit claims must use D1"
    planet = PLANETS.get(str(claim.get("planet", "")).strip().lower())
    if planet is None:
        return None, f"claim {index}: unknown planet"
    sign = SIGNS.get(str(claim.get("sign", "")).strip().lower())
    if sign is None:
        return None, f"claim {index}: unknown sign"
    house = claim.get("house")
    if house is not None:
        if isinstance(house, bool) or not isinstance(house, int) or not 1 <= house <= 12:
            return None, f"claim {index}: invalid house"
    return {
        "varga": varga.strip().upper(),
        "scope": scope.strip().lower(),
        "planet": planet,
        "sign": sign,
        "house": house,
    }, None


def _validate_dasha(index, dasha):
    if not isinstance(dasha, dict):
        return None, f"dasha {index}: not an object"
    level = dasha.get("level")
    if not isinstance(level, str) or level.strip().lower() not in DASHA_LEVELS:
        return None, f"dasha {index}: invalid level"
    lord = PLANETS.get(str(dasha.get("lord", "")).strip().lower())
    if lord not in DASHA_LORDS:
        return None, f"dasha {index}: lord must be Sun–Ketu"
    try:
        start = datetime.date.fromisoformat(str(dasha.get("start", "")))
        end = datetime.date.fromisoformat(str(dasha.get("end", "")))
    except ValueError:
        return None, f"dasha {index}: invalid date"
    if start > end:
        return None, f"dasha {index}: start must be on or before end"
    return {
        "level": level.strip().lower(),
        "lord": lord,
        "start": start.isoformat(),
        "end": end.isoformat(),
    }, None


def parse_claims(text):
    """Return {"claims": [...], "dashas": [...], "error": None} or an error string."""
    empty = {"claims": [], "dashas": []}
    raw, error = _raw_block(text)
    if error:
        return {**empty, "error": error}
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        return {**empty, "error": f"invalid JSON: {exc.msg}"}
    if not isinstance(payload, dict) or not isinstance(payload.get("claims"), list):
        return {**empty, "error": "invalid block: expected a claims list"}
    raw_dashas = payload.get("dashas", [])
    if not isinstance(raw_dashas, list):
        return {**empty, "error": "invalid block: expected a dashas list"}
    if not payload["claims"] and not raw_dashas:
        return {**empty, "error": "claims and dashas are both empty"}
    claims = []
    for index, claim in enumerate(payload["claims"], start=1):
        parsed, error = _validate_claim(index, claim)
        if error:
            return {**empty, "error": error}
        claims.append(parsed)
    dashas = []
    for index, dasha in enumerate(raw_dashas, start=1):
        parsed, error = _validate_dasha(index, dasha)
        if error:
            return {**empty, "error": error}
        dashas.append(parsed)
    return {"claims": claims, "dashas": dashas, "error": None}


def claim_keys(claims, dashas=None):
    """Stable comparison keys for A2."""
    keys = {
        f"{claim['scope']}:{claim['varga']}:{claim['planet']}:{claim['sign']}"
        for claim in claims
    }
    for dasha in dashas or []:
        keys.add(
            f"dasha:{dasha['level']}:{dasha['lord']}:{dasha['start']}..{dasha['end']}"
        )
    return keys


def _canonical(value):
    if not value:
        return None
    return SIGNS.get(str(value).strip().lower(), str(value).strip())


def check_structured_claims(claims, chart, dashas=None):
    """Compare structured claims to the chart; errors mean uncheckable input."""
    contradictions = []
    errors = []
    checked = 0
    dashas_checked = 0

    for claim in claims:
        varga = claim["varga"]
        scope = claim["scope"]
        planet = claim["planet"]
        sign = claim["sign"]
        house = claim["house"]
        label = "transit " if scope == "transit" else ""

        if scope == "transit" and varga != "D1":
            errors.append(f"transit {varga} {planet}: transit claims must use D1")
            continue

        if scope == "transit":
            data = ((chart.get("transit") or {}).get("planets") or {}).get(planet)
        elif planet == "Lagna":
            data = chart.get("lagna")
        else:
            data = (chart.get("planets") or {}).get(planet)
        if data is None:
            errors.append(f"{label}{planet}: no {scope} data")
            continue

        if house is not None and not (varga == "D1" and scope == "natal"):
            errors.append(f"{varga} {planet}: house is only valid for D1 natal")

        field = "sign" if varga == "D1" else f"{varga.lower()}_sign"
        expected = _canonical(data.get(field))
        if expected is None:
            errors.append(f"{varga} {planet}: no {varga} sign in chart")
        else:
            checked += 1
            if expected.lower() != sign.lower():
                contradictions.append(
                    f"{label}{varga} {planet} in {sign} (chart: {expected})"
                )

        if house is not None and varga == "D1" and scope == "natal":
            expected_house = 1 if planet == "Lagna" else data.get("house")
            if expected_house is None:
                errors.append(f"{varga} {planet}: no house in chart")
            elif int(expected_house) != house:
                contradictions.append(
                    f"{varga} {planet} in house {house} (chart: house {int(expected_house)})"
                )

    for dasha in dashas or []:
        level = dasha["level"]
        lord = dasha["lord"]
        start = dasha["start"]
        end = dasha["end"]
        data = (chart.get("dashas") or {}).get(level)
        if data is None:
            errors.append(f"dasha {level}: no {level} data")
            continue
        expected_lord = data.get("planet")
        if expected_lord is None:
            errors.append(f"dasha {level}: no lord in chart")
            continue
        dashas_checked += 1
        if expected_lord != lord:
            contradictions.append(f"dasha {level} {lord} (chart: {expected_lord})")
        expected_start = str(data.get("start"))
        expected_end = str(data.get("end"))
        if start != expected_start or end != expected_end:
            contradictions.append(
                f"dasha {level} window {start}..{end} "
                f"(chart: {expected_start}..{expected_end})"
            )

    return {
        "contradictions": contradictions,
        "checked": checked,
        "errors": errors,
        "dashas_checked": dashas_checked,
    }
