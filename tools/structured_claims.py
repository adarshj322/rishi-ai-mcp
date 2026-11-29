"""Parse the required CLAIMS block from a zero-human reading."""

import json
import re

from chart_claims import SIGNS

VARGA_RE = re.compile(r"^D(1|2|3|4|7|9|10|12|16|20|24|27|30|40|45|60)$", re.I)
PLANETS = {
    "sun": "Sun", "moon": "Moon", "mars": "Mars", "mercury": "Mercury",
    "jupiter": "Jupiter", "venus": "Venus", "saturn": "Saturn",
    "rahu": "Rahu", "ketu": "Ketu", "lagna": "Lagna", "ascendant": "Lagna",
}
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
    markers = list(MARKER_RE.finditer(text))
    if markers:
        start = text.find("{", markers[-1].end())
        if start != -1:
            block = _balanced(text, start)
            return (block or text[start:].strip()), None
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


def parse_claims(text):
    """Return {"claims": [...], "error": None} or an error string."""
    raw, error = _raw_block(text)
    if error:
        return {"claims": [], "error": error}
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        return {"claims": [], "error": f"invalid JSON: {exc.msg}"}
    if not isinstance(payload, dict) or not isinstance(payload.get("claims"), list):
        return {"claims": [], "error": "invalid block: expected a claims list"}
    if not payload["claims"]:
        return {"claims": [], "error": "claims list is empty"}
    claims = []
    for index, claim in enumerate(payload["claims"], start=1):
        parsed, error = _validate_claim(index, claim)
        if error:
            return {"claims": [], "error": error}
        claims.append(parsed)
    return {"claims": claims, "error": None}
