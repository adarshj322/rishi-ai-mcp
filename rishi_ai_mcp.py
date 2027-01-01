"""
RishiAI MCP Server — Vedic astrology tools via the Model Context Protocol.

Thin wrapper around the DashaFlow library. Exposes 13 tools:
  cast_vedic_chart, cast_transit_chart, calculate_compatibility_tool,
  check_muhurtha_tool, analyze_career_chart, get_dasha_periods_tool,
  get_strength_table_tool, get_yoga_list_tool, get_time_sensitivity_tool,
  get_transit_ingresses_tool, get_sade_sati_timeline_tool, get_gochara_tool,
  validate_chart_evidence.

Install:  pip install rishi-ai-mcp
Run:      rishi-ai-mcp            (console entry-point)
  or:     python rishi_ai_mcp.py  (direct)
"""

__version__ = "1.7.0"
__commit__ = "unknown"

import argparse
import copy
import math
import re
import shutil
import subprocess
import sys
from datetime import date as _date
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import dashaflow
from typing import Dict, Any
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from dashaflow import (
    cast_chart,
    cast_transit,
    calculate_compatibility,
    check_muhurtha,
    analyze_career,
    summarize_chart,
    get_dasha_periods,
    get_strength_table,
    get_yoga_list,
    get_time_sensitivity,
    get_transit_ingresses,
    get_sade_sati_timeline,
    get_gochara,
)
from dashaflow.constants import NAKSHATRAS as _ENGINE_NAKSHATRAS
from dashaflow.errors import DashaFlowError, InvalidInputError
from dashaflow.nakshatra import get_nakshatra


def _provenance(ayanamsha: str) -> Dict[str, Any]:
    """Version and build provenance for every reading's R6 line."""
    try:
        import swisseph as swe

        swisseph_version = getattr(swe, "version", "unknown")
    except ImportError:  # pragma: no cover - dashaflow normally provides it
        swisseph_version = "unknown"
    return {
        "server": "rishi-ai-mcp",
        "version": __version__,
        "commit": __commit__,
        "engine": "dashaflow",
        "engine_version": getattr(dashaflow, "__version__", "unknown"),
        "swisseph_version": swisseph_version,
        "ayanamsha": ayanamsha,
    }


def _raise(err: Exception) -> None:
    """Convert engine errors to MCP ToolError (isError) with guidance."""
    if isinstance(err, DashaFlowError):
        raise ToolError(str(err)) from err
    raise ToolError(f"Unexpected error: {err}") from err


INSTALL_HOSTS = ("codex", "opencode")


def _skill_source_dir() -> Path:
    return Path(__file__).resolve().parent / "skills" / "rishi-reading"


def _run_host_command(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


def install_hosts(
    hosts: list[str],
    *,
    home: Path | None = None,
    dry_run: bool = False,
    runner=None,
) -> int:
    """Copy the bundled skill and configure Codex/OpenCode's local MCP entry."""
    selected: list[str] = []
    for raw in hosts:
        host = raw.lower()
        if host == "all":
            candidates = list(INSTALL_HOSTS)
        elif host in INSTALL_HOSTS:
            candidates = [host]
        else:
            print(f"Unknown host '{raw}'. Choose: codex, opencode, all.")
            return 2
        for candidate in candidates:
            if candidate not in selected:
                selected.append(candidate)

    source = _skill_source_dir()
    if not source.is_dir():
        print(f"Bundled rishi-reading skill not found at {source}")
        return 1

    base = Path(home) if home is not None else Path.home()
    run = runner or _run_host_command
    package = f"rishi-ai-mcp=={__version__}"
    targets = {
        "codex": (
            base / ".codex" / "skills" / "rishi-reading",
            ["codex", "mcp", "add", "vedic-astrology", "--", "uvx", package],
        ),
        "opencode": (
            base / ".config" / "opencode" / "skills" / "rishi-reading",
            ["opencode", "mcp", "add", "--global", "vedic-astrology",
             "--", "uvx", package],
        ),
    }

    for host in selected:
        destination, command = targets[host]
        if dry_run:
            print(f"[dry-run] would install skill to {destination}")
            print(f"[dry-run] would run: {' '.join(command)}")
            continue
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(source, destination, dirs_exist_ok=True)
            print(f"Installed rishi-reading skill to {destination}")
            run(command)
            print(f"Configured vedic-astrology MCP in {host}")
        except FileNotFoundError:
            print(f"{host} CLI not found. Skill copied to {destination}; "
                  f"run manually: {' '.join(command)}")
            return 1
        except subprocess.CalledProcessError as exc:
            print(f"{host} command failed ({exc}). Skill copied to "
                  f"{destination}; run manually: {' '.join(command)}")
            return 1
    return 0


def _install_cli(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="rishi-ai-mcp install")
    parser.add_argument("--host", choices=("codex", "opencode", "all"),
                        default="all")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    return install_hosts([args.host], dry_run=args.dry_run)


_EVIDENCE_SIGNS = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]
_EVIDENCE_GRAHAS = [
    "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu",
]
_EVIDENCE_GRAHA_ALIASES = {
    "su": "Sun", "surya": "Sun", "sun": "Sun",
    "mo": "Moon", "chandra": "Moon", "moon": "Moon",
    "ma": "Mars", "mars": "Mars", "kuja": "Mars",
    "me": "Mercury", "mercury": "Mercury", "merc": "Mercury", "budha": "Mercury",
    "ju": "Jupiter", "jupiter": "Jupiter", "jupt": "Jupiter", "guru": "Jupiter",
    "ve": "Venus", "venus": "Venus", "venu": "Venus", "shukra": "Venus",
    "sa": "Saturn", "saturn": "Saturn", "satn": "Saturn", "shani": "Saturn",
    "ra": "Rahu", "rahu": "Rahu",
    "ke": "Ketu", "ketu": "Ketu",
}
_SUPPORTED_AYANAMSHAS = {
    "lahiri", "lahiri_icrc", "true_citra", "raman", "krishnamurti",
    "krishnamurti_vp291", "yukteshwar", "fagan_bradley",
}


def _evidence_issue(severity: str, code: str, field: str, message: str) -> Dict[str, Any]:
    return {"severity": severity, "code": code, "field": field, "message": message}


def _parse_degree(value):
    """Parse 'DD-MM-SS' / 'DD:MM:SS' degree-within-sign strings to decimal."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return round(float(value), 6) if math.isfinite(float(value)) else None
    if not isinstance(value, str):
        return None
    text = value.strip().replace("°", "-").replace("′", "-").replace("'", "-")
    text = text.replace("″", "").replace('"', "")
    match = re.fullmatch(r"(-?\d+(?:\.\d+)?)(?:[-:](\d+(?:\.\d+)?))?(?:[-:](\d+(?:\.\d+)?))?", text)
    if not match:
        return None
    degrees = float(match.group(1))
    minutes = float(match.group(2) or 0)
    seconds = float(match.group(3) or 0)
    sign = -1 if degrees < 0 else 1
    return round(sign * (abs(degrees) + minutes / 60 + seconds / 3600), 6)


def _canonical_sign(value):
    if not isinstance(value, str):
        return value
    text = value.strip().lower()
    for sign in _EVIDENCE_SIGNS:
        if text == sign.lower():
            return sign
    return value


def _canonical_ayanamsha(value):
    if not isinstance(value, str):
        return value
    text = value.strip().lower().replace(" ", "_")
    text = text.replace("lahiri_(icrc)", "lahiri_icrc")
    return text


def _normalize_evidence(evidence: Dict[str, Any]) -> Dict[str, Any]:
    normalized = copy.deepcopy(evidence)
    ayanamsha = normalized.get("ayanamsha")
    if isinstance(ayanamsha, dict) and isinstance(ayanamsha.get("variant"), str):
        ayanamsha["variant"] = _canonical_ayanamsha(ayanamsha["variant"])
    lagna = normalized.get("lagna")
    if isinstance(lagna, dict):
        if "sign" in lagna:
            lagna["sign"] = _canonical_sign(lagna["sign"])
        if "degree" in lagna:
            parsed = _parse_degree(lagna["degree"])
            if parsed is not None:
                lagna["degree"] = parsed
    planets = normalized.get("planets")
    if isinstance(planets, dict):
        canonical = {}
        for key, entry in planets.items():
            canonical_key = _EVIDENCE_GRAHA_ALIASES.get(str(key).strip().lower(), key)
            if isinstance(entry, dict):
                entry = dict(entry)
                if "sign" in entry:
                    entry["sign"] = _canonical_sign(entry["sign"])
                if "degree" in entry:
                    parsed = _parse_degree(entry["degree"])
                    if parsed is not None:
                        entry["degree"] = parsed
            canonical[canonical_key] = entry
        normalized["planets"] = canonical
    birth = normalized.get("birth")
    if isinstance(birth, dict):
        for field in ("latitude", "latitude_deg", "lon", "longitude"):
            value = birth.get(field)
            if isinstance(value, str):
                try:
                    birth[field] = float(value)
                except ValueError:
                    pass
        for field in ("date", "time", "timezone"):
            if isinstance(birth.get(field), str):
                birth[field] = birth[field].strip()
    return normalized


def _evidence_birth_cast_capable(normalized: Dict[str, Any]) -> bool:
    birth = normalized.get("birth")
    if not isinstance(birth, dict):
        return False
    try:
        _date.fromisoformat(str(birth.get("date") or ""))
    except ValueError:
        return False
    time_text = str(birth.get("time") or "")
    if not re.fullmatch(r"\d{2}:\d{2}(:\d{2})?", time_text):
        return False
    hours, minutes, *_rest = (int(part) for part in time_text.split(":"))
    if not (0 <= hours <= 23 and 0 <= minutes <= 59):
        return False
    lat = birth.get("latitude")
    lon = birth.get("longitude", birth.get("lon"))
    if isinstance(lat, bool) or isinstance(lon, bool):
        return False
    try:
        lat_f, lon_f = float(lat), float(lon)
    except (TypeError, ValueError):
        return False
    if not (math.isfinite(lat_f) and math.isfinite(lon_f)):
        return False
    if not (-90 <= lat_f <= 90 and -180 <= lon_f <= 180):
        return False
    timezone = birth.get("timezone")
    if not isinstance(timezone, str) or not timezone:
        return False
    try:
        ZoneInfo(timezone)
    except (ZoneInfoNotFoundError, ValueError):
        return False
    ayanamsha = normalized.get("ayanamsha")
    if isinstance(ayanamsha, dict):
        variant = ayanamsha.get("variant")
        if variant:
            if _canonical_ayanamsha(str(variant)) not in _SUPPORTED_AYANAMSHAS:
                return False
        elif ayanamsha.get("raw_text") or ayanamsha.get("status") == "read":
            # A label was printed but could not be resolved: never silently
            # fall through to the default (Lahiri) cast.
            return False
    return True


def _is_wellformed_dasha_period(period) -> bool:
    if not isinstance(period, dict):
        return False
    if period.get("level", 1) != 1:
        return False
    lord = _EVIDENCE_GRAHA_ALIASES.get(
        str(period.get("lord") or "").strip().lower(), period.get("lord"))
    if lord not in _VIMSHOTTARI_SEQUENCE:
        return False
    try:
        start = _date.fromisoformat(str(period.get("start"))[:10])
        end = _date.fromisoformat(str(period.get("end"))[:10])
    except ValueError:
        return False
    return end > start


def _evidence_capabilities(normalized: Dict[str, Any]) -> Dict[str, Any]:
    planets = normalized.get("planets") if isinstance(normalized.get("planets"), dict) else {}
    lagna = normalized.get("lagna") if isinstance(normalized.get("lagna"), dict) else {}

    def _has_degree(entry):
        degree = entry.get("degree") if isinstance(entry, dict) else None
        return isinstance(degree, (int, float)) and not isinstance(degree, bool) \
            and 0 <= float(degree) < 30

    def _has_nak(entry):
        if not isinstance(entry, dict):
            return False
        pada = entry.get("pada")
        return bool(entry.get("nakshatra")) and isinstance(pada, int) \
            and not isinstance(pada, bool) and 1 <= pada <= 4

    full_degrees = all(_has_degree(planets.get(name)) for name in _EVIDENCE_GRAHAS)
    chart_names = sorted(normalized.get("charts").keys()) \
        if isinstance(normalized.get("charts"), dict) else []
    dashas = normalized.get("dashas") if isinstance(normalized.get("dashas"), dict) else {}
    supporting = normalized.get("supporting_tables") \
        if isinstance(normalized.get("supporting_tables"), dict) else {}
    d1 = normalized.get("charts", {}).get("d1") \
        if isinstance(normalized.get("charts"), dict) else None
    nak_ok = all(_has_nak(planets.get(name)) for name in _EVIDENCE_GRAHAS) \
        and (not lagna or _has_nak(lagna))
    return {
        "birth_cast": _evidence_birth_cast_capable(normalized),
        "full_planetary_degrees": full_degrees,
        "lagna_degree": _has_degree(lagna),
        "nakshatra_pada": nak_ok,
        "dashas": {"vimshottari": any(
            _is_wellformed_dasha_period(p)
            for p in (dashas.get("vimshottari") or [])
            if isinstance(dashas.get("vimshottari"), list))},
        "varga_charts": chart_names,
        "shadbala": bool(supporting.get("shadbala")),
        "ashtakavarga": bool(supporting.get("ashtakavarga")),
        "chalit": bool(supporting.get("chalit")),
        "sign_house_only": bool(
            isinstance(d1, dict) and d1.get("houses") and not full_degrees),
    }


_NAKSHATRA_ALIASES = {
    "purvashadha": "purvaashadha",
    "uttarashadha": "uttaraashadha",
    "purvaphalgini": "purvaphalguni",
    "purvaphulguni": "purvaphalguni",
    "purvabhadra": "purvabhadrapada",
    "uttarabhadra": "uttarabhadrapada",
    "uttaraphal": "uttaraphalguni",
    "uttaraphalgini": "uttaraphalguni",
    "pashyami": "pushya",
    "satabhisa": "shatabhisha",
    "shatabhisa": "shatabhisha",
    "mrigasira": "mrigashira",
    "mrigasirsha": "mrigashira",
}
_VIMSHOTTARI_SEQUENCE = [
    "Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu",
    "Jupiter", "Saturn", "Mercury",
]


def _compact_name(value) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value or "").lower())


def _canonical_nak_key(value) -> str:
    compact = _compact_name(value)
    return _NAKSHATRA_ALIASES.get(compact, compact)


def _evidence_consistency_issues(evidence, normalized):
    issues = []
    original_planets = evidence.get("planets") if isinstance(evidence, dict) else None
    if isinstance(original_planets, dict):
        seen = {}
        for key in original_planets:
            canonical = _EVIDENCE_GRAHA_ALIASES.get(str(key).strip().lower(), key)
            if canonical in seen:
                issues.append(_evidence_issue(
                    "fatal", "DUPLICATE_PLANET", f"planets.{canonical}",
                    f"Duplicate planet entry for {canonical}."))
            seen[canonical] = key

    planets = normalized.get("planets") if isinstance(normalized.get("planets"), dict) else {}
    entries = []
    if isinstance(normalized.get("lagna"), dict):
        entries.append(("lagna", normalized["lagna"]))
    entries.extend((name, entry) for name, entry in planets.items()
                   if name in _EVIDENCE_GRAHAS and isinstance(entry, dict))
    for label, entry in entries:
        field = f"lagna" if label == "lagna" else f"planets.{label}"
        sign = entry.get("sign")
        sign_idx = None
        if sign is not None:
            if sign in _EVIDENCE_SIGNS:
                sign_idx = _EVIDENCE_SIGNS.index(sign)
            else:
                issues.append(_evidence_issue(
                    "fatal", "INVALID_SIGN", field,
                    f"{label}: unknown sign {sign!r}."))
        degree = entry.get("degree")
        degree_ok = False
        if degree is not None:
            if isinstance(degree, bool) or not isinstance(degree, (int, float)):
                issues.append(_evidence_issue(
                    "fatal", "DEGREE_INVALID", f"{field}.degree",
                    f"{label}: degree is not numeric."))
            elif not (0 <= float(degree) < 30):
                issues.append(_evidence_issue(
                    "fatal", "DEGREE_OUT_OF_RANGE", f"{field}.degree",
                    f"{label}: degree {degree} is outside [0, 30)."))
            else:
                degree_ok = True
        nakshatra = entry.get("nakshatra")
        if nakshatra and sign_idx is not None and degree_ok:
            expected = get_nakshatra(sign_idx * 30 + float(degree))
            supplied = _canonical_nak_key(nakshatra)
            known = _canonical_nak_key(expected["name"])
            canonical_keys = {_canonical_nak_key(n["name"])
                                for n in _ENGINE_NAKSHATRAS}
            if supplied not in canonical_keys:
                issues.append(_evidence_issue(
                    "warning", "NAKSHATRA_UNKNOWN", f"{field}.nakshatra",
                    f"{label}: unknown nakshatra {nakshatra!r}."))
            else:
                pada = entry.get("pada")
                pada_ok = pada is None or (
                    isinstance(pada, int) and not isinstance(pada, bool)
                    and 1 <= pada <= 4)
                if supplied != known or (pada is not None
                                         and (not pada_ok or pada != expected["pada"])):
                    issues.append(_evidence_issue(
                        "fatal", "NAKSHATRA_MISMATCH", field,
                        f"{label}: nakshatra/pada does not match sign and degree "
                        f"(expected {expected['name']} pada {expected['pada']})."))

    charts = normalized.get("charts") if isinstance(normalized.get("charts"), dict) else {}
    d1 = charts.get("d1") if isinstance(charts.get("d1"), dict) else {}
    lagna_sign = normalized.get("lagna", {}).get("sign") \
        if isinstance(normalized.get("lagna"), dict) else None
    for house_entry in d1.get("houses") or []:
        if not isinstance(house_entry, dict):
            continue
        for raw_name in house_entry.get("planets") or []:
            canonical = _EVIDENCE_GRAHA_ALIASES.get(str(raw_name).strip().lower())
            planet = planets.get(canonical) if canonical else None
            if not isinstance(planet, dict):
                continue
            conflict = False
            entry_sign = house_entry.get("sign")
            if entry_sign and planet.get("sign") and entry_sign != planet["sign"]:
                conflict = True
            elif isinstance(house_entry.get("house"), int) \
                    and lagna_sign in _EVIDENCE_SIGNS \
                    and planet.get("sign") in _EVIDENCE_SIGNS:
                expected_house = ((_EVIDENCE_SIGNS.index(planet["sign"])
                                   - _EVIDENCE_SIGNS.index(lagna_sign)) % 12) + 1
                conflict = house_entry["house"] != expected_house
            if conflict:
                issues.append(_evidence_issue(
                    "fatal", "CONFLICTING_FACTS", "charts.d1",
                    f"{canonical}: chart occupancy conflicts with planetary "
                    f"position (house {house_entry.get('house')})."))

    ayanamsha = normalized.get("ayanamsha")
    if isinstance(ayanamsha, dict):
        variant = ayanamsha.get("variant")
        if variant:
            variant_text = str(variant)
            if variant_text.endswith("?") or "ambiguous" in variant_text.lower():
                issues.append(_evidence_issue(
                    "warning", "AYANAMSHA_AMBIGUOUS", "ayanamsha.variant",
                    "Ayanamsha label is ambiguous; cast path is disabled."))
            elif _canonical_ayanamsha(variant_text) not in _SUPPORTED_AYANAMSHAS:
                issues.append(_evidence_issue(
                    "warning", "AYANAMSHA_UNSUPPORTED", "ayanamsha.variant",
                    f"Unsupported ayanamsha variant {variant!r}; cast path is "
                    f"disabled and no silent default is applied."))
        elif ayanamsha.get("raw_text") and ayanamsha.get("status") == "read":
            issues.append(_evidence_issue(
                "warning", "AYANAMSHA_AMBIGUOUS", "ayanamsha.variant",
                "Ayanamsha was printed but could not be resolved."))

    images = normalized.get("images")
    if isinstance(images, list) and len(images) > 1:
        chart_ids = [img.get("chart_id") for img in images
                     if isinstance(img, dict) and img.get("chart_id")]
        if len(chart_ids) != len(images) or len(set(chart_ids)) != 1:
            issues.append(_evidence_issue(
                "warning", "IDENTITY_UNVERIFIED", "images",
                "Multiple images do not carry one shared chart_id; "
                "chart identity is unverified."))

    dashas = normalized.get("dashas") if isinstance(normalized.get("dashas"), dict) else {}
    periods = dashas.get("vimshottari")
    if isinstance(periods, list) and periods:
        level1 = [p for p in periods
                  if isinstance(p, dict) and p.get("level", 1) == 1]
        invalid = False
        previous = None
        for period in level1:
            lord = _EVIDENCE_GRAHA_ALIASES.get(
                str(period.get("lord") or "").strip().lower(),
                period.get("lord"))
            try:
                start = _date.fromisoformat(str(period.get("start"))[:10])
                end = _date.fromisoformat(str(period.get("end"))[:10])
            except ValueError:
                invalid = True
                break
            if end <= start:
                invalid = True
                break
            if previous is not None:
                prev_lord, prev_start = previous
                if lord in _VIMSHOTTARI_SEQUENCE and prev_lord in _VIMSHOTTARI_SEQUENCE:
                    expected = _VIMSHOTTARI_SEQUENCE[
                        (_VIMSHOTTARI_SEQUENCE.index(prev_lord) + 1)
                        % len(_VIMSHOTTARI_SEQUENCE)]
                    if lord != expected or start < prev_start:
                        invalid = True
                        break
                elif start < prev_start:
                    invalid = True
                    break
            previous = (lord, start)
        if periods and not any(_is_wellformed_dasha_period(p) for p in periods):
            invalid = True
        if invalid:
            issues.append(_evidence_issue(
                "warning", "DASHA_SEQUENCE_INVALID", "dashas.vimshottari",
                "Vimshottari periods are not in valid sequence/order; "
                "dasha capability is disabled."))
    return issues


_EMPTY_CAPABILITIES = {
    "birth_cast": False,
    "full_planetary_degrees": False,
    "lagna_degree": False,
    "nakshatra_pada": False,
    "dashas": {"vimshottari": False},
    "varga_charts": [],
    "shadbala": False,
    "ashtakavarga": False,
    "chalit": False,
    "sign_house_only": False,
}

mcp = FastMCP(
    "vedic-astrology",
    instructions="Vedic Astrology chart calculator using Swiss Ephemeris (Sidereal Lahiri)",
)


@mcp.tool()
def cast_vedic_chart(
    dob: str,
    time: str,
    lat: float,
    lon: float,
    timezone: str,
    query_date: str = "",
    detail: str = "compact",
    gender: str = "",
    ayanamsha: str = "lahiri",
) -> Dict[str, Any]:
    """
    Calculate a Vedic birth chart (sidereal; Lahiri ayanamsha by default).

    detail="compact" (default, <4KB): lagna, condensed planets
    (sign/house/nakshatra/dignity + vargottama/yogakaraka flags), active
    dasha lords (Vimshottari/Yogini/Chara — no timelines), yoga names,
    strength totals, SAV, dosha flags, birth-time sensitivity verdict
    (robust/borderline/fragile). Each section names the slice tool for
    full data.
    detail="full": the complete chart (planets with 14 vargas, 5-level
    dasha timelines for all 3 systems, full yogas, Shadbala, Vimshopaka,
    Sodhita Ashtakavarga, Jaimini, Bhava Chalit, avasthas, doshas), plus
    the birth-time sensitivity verdict.

    Full output keys: metadata, panchang, lagna, planets, dashas,
    yogini_dasha, chara_dasha, yogas, ashtakavarga, sodhita_ashtakavarga,
    jaimini_karakas, shadbala, vimshopaka, bhava_chalit, avasthas,
    kaal_sarpa, graha_yuddha, gandanta, arudha_padas, upapada, karakamsha,
    time_sensitivity.
    Planet dignity is one of: exalted, mooltrikona, own_sign, great_friend,
    friend, neutral, enemy, great_enemy, debilitated.

    Parameters:
        dob: Date of birth as "YYYY-MM-DD" (e.g. "1990-04-15")
        time: Time of birth as "HH:MM[:SS]" in 24-hour format (e.g. "14:30")
        lat: Birth latitude as decimal degrees (e.g. 28.6139 for New Delhi)
        lon: Birth longitude as decimal degrees (e.g. 77.2090 for New Delhi)
        timezone: IANA timezone string (e.g. "Asia/Kolkata", "America/New_York")
        query_date: Optional date for Dasha lookup as "YYYY-MM-DD". Defaults to today.
        detail: "compact" (default) or "full" (complete chart).
        gender: Optional "male" / "female" — interpretation framing only
            (e.g. Stree Deergha context). Does not change calculations.
        ayanamsha: One of lahiri (default), lahiri_icrc, true_citra, raman,
            krishnamurti, krishnamurti_vp291, yukteshwar, fagan_bradley.
    """
    try:
        if gender and gender not in ("male", "female"):
            raise InvalidInputError(
                f"Invalid gender '{gender}'. Expected 'male' or 'female'.")
        if detail not in ("compact", "full"):
            raise InvalidInputError(
                f"Invalid detail '{detail}'. Expected 'compact' or 'full'.")
        chart = cast_chart(dob, time, lat, lon, timezone, query_date or None,
                           ayanamsha=ayanamsha)
        sensitivity = get_time_sensitivity(
            dob, time, lat, lon, timezone, query_date=query_date or None,
            ayanamsha=ayanamsha)
        if detail == "compact":
            result = summarize_chart(chart, detail=detail,
                                     time_sensitivity=sensitivity)
        else:
            result = summarize_chart(chart, detail=detail)
            result["time_sensitivity"] = sensitivity
        if gender:
            result["interpretation_context"] = {"gender": gender}
        result["provenance"] = _provenance(ayanamsha)
        return result
    except Exception as e:
        _raise(e)


@mcp.tool()
def validate_chart_evidence(evidence: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and normalize a host-extracted Vedic chart evidence packet.

    Stateless input validation only: no image bytes, no calculation, no
    chart facts are invented. Returns normalized packet, issues, and the
    interpretation capabilities the packet can support.
    """
    if not isinstance(evidence, dict):
        issue = _evidence_issue(
            "fatal", "SCHEMA_INVALID", "evidence",
            "Chart evidence packet must be an object.")
        return {"schema_version": "1.0", "valid": False, "normalized": {},
                "issues": [issue],
                "capabilities": copy.deepcopy(_EMPTY_CAPABILITIES)}
    if evidence.get("schema_version") != "1.0":
        issue = _evidence_issue(
            "fatal", "UNSUPPORTED_SCHEMA_VERSION", "schema_version",
            "Unsupported chart evidence schema_version; expected '1.0'.")
        return {"schema_version": "1.0", "valid": False, "normalized": {},
                "issues": [issue],
                "capabilities": copy.deepcopy(_EMPTY_CAPABILITIES)}
    normalized = _normalize_evidence(evidence)
    issues: list = []
    has_facts = bool(normalized.get("lagna") or normalized.get("planets")
                     or normalized.get("charts") or normalized.get("dashas")
                     or normalized.get("supporting_tables"))
    if not has_facts:
        issues.append(_evidence_issue(
            "fatal", "NO_CHART_FACTS", "evidence",
            "No chart facts were provided to validate."))
    issues.extend(_evidence_consistency_issues(evidence, normalized))
    capabilities = _evidence_capabilities(normalized)
    if any(issue["code"] == "DASHA_SEQUENCE_INVALID" for issue in issues):
        capabilities["dashas"]["vimshottari"] = False
    valid = not any(issue["severity"] == "fatal" for issue in issues)
    return {
        "schema_version": "1.0",
        "valid": valid,
        "normalized": normalized,
        "issues": issues,
        "capabilities": capabilities,
    }


@mcp.tool()
def cast_transit_chart(
    transit_date: str,
    dob: str,
    time: str,
    lat: float,
    lon: float,
    timezone: str = "Asia/Kolkata",
    ayanamsha: str = "lahiri",
) -> Dict[str, Any]:
    """
    Calculate planetary transits for a given date overlaid on a natal chart.

    Returns (JSON):
    - `planets`: For each transit planet:
      - `sign`, `degree`, `is_retrograde`, `nakshatra`
      - `sav_points`: Ashtakavarga points in the transiting sign
      - `house_from_lagna`, `house_from_moon`
    - `sade_sati`: `{ active, phase, saturn_transit_sign, natal_moon_sign }`
    - `rahu_ketu_axis`: `{ rahu_house_from_lagna, ketu_house_from_lagna, rahu_sign, ketu_sign }`

    Parameters:
        transit_date: The date to compute transits for as "YYYY-MM-DD" (e.g. "2026-02-28")
        dob: Date of birth as "YYYY-MM-DD"
        time: Time of birth as "HH:MM" in 24-hour format
        lat: Birth latitude as decimal degrees
        lon: Birth longitude as decimal degrees
        timezone: IANA timezone string (defaults to "Asia/Kolkata")
        ayanamsha: One of lahiri (default), lahiri_icrc, true_citra, raman,
            krishnamurti, krishnamurti_vp291, yukteshwar, fagan_bradley.
    """
    try:
        result = cast_transit(transit_date, dob, time, lat, lon, timezone,
                              ayanamsha=ayanamsha)
        result["provenance"] = _provenance(ayanamsha)
        return result
    except Exception as e:
        _raise(e)


@mcp.tool()
def get_transit_ingresses_tool(
    dob: str,
    time: str,
    lat: float,
    lon: float,
    timezone: str,
    start_date: str,
    end_date: str,
    bodies: list[str] | None = None,
    ayanamsha: str = "lahiri",
) -> Dict[str, Any]:
    """
    Exact sign-ingress instants for selected bodies over a date range.

    Answers "when does Saturn enter Pisces?" with the precise instant, not
    just the sign on a given day. Retrograde re-entries appear as separate
    events, because a body that backs over a boundary really does cross it
    twice.

    Returns (JSON):
    - `range`: { `start`, `end` } (inclusive local dates)
    - `bodies`: the bodies scanned
    - `ingresses`: chronological list of { `planet`, `date` (local calendar
      date), `instant_utc` (minute precision), `from_sign`, `to_sign`,
      `direction` (direct/retrograde), `house_from_lagna`, `house_from_moon` }

    Parameters:
        dob, time, lat, lon, timezone: birth details (time "HH:MM[:SS]")
        start_date, end_date: "YYYY-MM-DD", inclusive, 15 years maximum
        bodies: optional list; default Jupiter, Saturn, Rahu. Allowed: Sun,
            Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu. Moon is
            rejected (changes sign every ~2.25 days) — use cast_transit_chart.
        ayanamsha: One of lahiri (default), lahiri_icrc, true_citra, raman,
            krishnamurti, krishnamurti_vp291, yukteshwar, fagan_bradley.
    """
    try:
        return get_transit_ingresses(
            dob, time, lat, lon, timezone, start_date, end_date, bodies=bodies,
            ayanamsha=ayanamsha)
    except Exception as e:
        _raise(e)


@mcp.tool()
def get_sade_sati_timeline_tool(
    dob: str,
    time: str,
    lat: float,
    lon: float,
    timezone: str,
    start_date: str,
    end_date: str,
    merge_gap_days: int = 180,
    ayanamsha: str = "lahiri",
) -> Dict[str, Any]:
    """
    Sade Sati timeline: Saturn's rising, peak, and setting phases over the
    natal Moon, as disjoint date spans.

    Answers "when is my Sade Sati and when does it end?". Short gaps where
    Saturn steps outside the 12th/1st/2nd from the Moon are absorbed into the
    surrounding span when they are <= `merge_gap_days`; a retrograde excursion
    into a different phase stays its own span and also appears in `crossings`.

    Returns (JSON):
    - `natal_moon_sign`, `range`, `merge_gap_days`
    - `active_at_start`, `active_at_end`: whether Sade Sati is on at each edge
    - `spans`: { `phase` (rising/peak/setting), `start`, `end`, `days`,
      `gap_days`, `in_phase_days`, `interruptions`, `starts_before_range`,
      `ends_after_range` }. Range-edge flags mean the span was clipped, not
      that it began/ended there.
    - `crossings`: every Saturn sign change with `date`, `instant_utc`,
      `from_sign`, `to_sign`, `from_phase`, `to_phase`, `direction`.

    Parameters:
        dob, time, lat, lon, timezone: birth details (time "HH:MM[:SS]")
        start_date, end_date: "YYYY-MM-DD", inclusive, 15 years maximum
        merge_gap_days: absorb off gaps up to this many days (default 180;
            0 returns literal spans)
        ayanamsha: One of lahiri (default), lahiri_icrc, true_citra, raman,
            krishnamurti, krishnamurti_vp291, yukteshwar, fagan_bradley.
    """
    try:
        return get_sade_sati_timeline(
            dob, time, lat, lon, timezone, start_date, end_date,
            merge_gap_days=merge_gap_days, ayanamsha=ayanamsha)
    except Exception as e:
        _raise(e)


@mcp.tool()
def get_gochara_tool(
    dob: str,
    time: str,
    lat: float,
    lon: float,
    timezone: str,
    transit_date: str,
    ayanamsha: str = "lahiri",
) -> Dict[str, Any]:
    """
    Transit quality from the natal Moon on one date, weighted by natal SAV.

    Each transiting planet is scored by its house from the natal Moon against
    the classical favourable-house table; the natal sign's Sarvashtakavarga
    points then temper the verdict. Reference is always the Moon, the classical
    gochara reference.

    Returns (JSON):
    - `transit_date`, `reference` ("moon"), `natal_moon_sign`
    - `sav_average`: mean of the 12 natal SAV values
    - `planets`: per planet { `sign`, `house_from_moon`, `is_retrograde`,
      `sav_points`, `house_quality` (favorable/unfavorable),
      `weighted_verdict` (favorable/mixed/unfavorable), `notes` }
      Notes state the house rule, the SAV comparison, and for Rahu/Ketu the
      "Raman convention (nodes)" provenance (BPHS gives no node transit rules).

    Parameters:
        dob, time, lat, lon, timezone: birth details (time "HH:MM[:SS]")
        transit_date: "YYYY-MM-DD"
        ayanamsha: One of lahiri (default), lahiri_icrc, true_citra, raman,
            krishnamurti, krishnamurti_vp291, yukteshwar, fagan_bradley.
    """
    try:
        return get_gochara(dob, time, lat, lon, timezone, transit_date,
                           ayanamsha=ayanamsha)
    except Exception as e:
        _raise(e)


@mcp.tool()
def get_dasha_periods_tool(
    dob: str,
    time: str,
    lat: float,
    lon: float,
    timezone: str,
    query_date: str = "",
    ayanamsha: str = "lahiri",
) -> Dict[str, Any]:
    """
    Full dasha chains with dates for all three timing systems.

    Drill-down for the compact chart's dasha section. Returns Vimshottari
    (Maha→Prana + 120-year timeline), Yogini (Maha/Antar/Pratyantar +
    36-year cycles), and Chara (sign Maha/Antar + timeline).

    Parameters: same birth details as cast_vedic_chart.
        ayanamsha: One of lahiri (default), lahiri_icrc, true_citra, raman,
            krishnamurti, krishnamurti_vp291, yukteshwar, fagan_bradley.
    """
    try:
        chart = cast_chart(dob, time, lat, lon, timezone, query_date or None,
                           ayanamsha=ayanamsha)
        return get_dasha_periods(chart)
    except Exception as e:
        _raise(e)


@mcp.tool()
def get_strength_table_tool(
    dob: str,
    time: str,
    lat: float,
    lon: float,
    timezone: str,
    query_date: str = "",
    ayanamsha: str = "lahiri",
) -> Dict[str, Any]:
    """
    Per-planet strength table: Shadbala rupas + requirement + is_strong,
    Vimshopaka total + band, Sodhya Pinda.

    Drill-down for the compact chart's strengths section.

    Parameters: same birth details as cast_vedic_chart.
        ayanamsha: One of lahiri (default), lahiri_icrc, true_citra, raman,
            krishnamurti, krishnamurti_vp291, yukteshwar, fagan_bradley.
    """
    try:
        chart = cast_chart(dob, time, lat, lon, timezone, query_date or None,
                           ayanamsha=ayanamsha)
        return get_strength_table(chart)
    except Exception as e:
        _raise(e)


@mcp.tool()
def get_time_sensitivity_tool(
    dob: str,
    time: str,
    lat: float,
    lon: float,
    timezone: str,
    query_date: str = "",
    ayanamsha: str = "lahiri",
) -> Dict[str, Any]:
    """
    Birth-time sensitivity: how fragile this chart is to time uncertainty.

    Re-casts at +-4 minutes and reports what moves (Lagna sign/degree,
    Moon pada, houses, Vimshottari balance lord) with a verdict:
    robust (nothing structural moves), borderline (a cusp lies within
    one window of movement — twice the error would flip it), or fragile
    (a flip inside the window). Advise the user to verify birth time
    when the verdict is not robust.

    Parameters: same birth details as cast_vedic_chart.
    time accepts "HH:MM[:SS]".
        ayanamsha: One of lahiri (default), lahiri_icrc, true_citra, raman,
            krishnamurti, krishnamurti_vp291, yukteshwar, fagan_bradley.
    """
    try:
        return get_time_sensitivity(
            dob, time, lat, lon, timezone, query_date=query_date or None,
            ayanamsha=ayanamsha)
    except Exception as e:
        _raise(e)


@mcp.tool()
def get_yoga_list_tool(
    dob: str,
    time: str,
    lat: float,
    lon: float,
    timezone: str,
    query_date: str = "",
    ayanamsha: str = "lahiri",
) -> Dict[str, Any]:
    """
    Full yoga entries: name, formed_by planets, description.

    Drill-down for the compact chart's yoga names.

    Parameters: same birth details as cast_vedic_chart.
        ayanamsha: One of lahiri (default), lahiri_icrc, true_citra, raman,
            krishnamurti, krishnamurti_vp291, yukteshwar, fagan_bradley.
    """
    try:
        chart = cast_chart(dob, time, lat, lon, timezone, query_date or None,
                           ayanamsha=ayanamsha)
        return {"yogas": get_yoga_list(chart)}
    except Exception as e:
        _raise(e)


@mcp.tool()
def calculate_compatibility_tool(
    dob1: str, time1: str, lat1: float, lon1: float, tz1: str,
    dob2: str, time2: str, lat2: float, lon2: float, tz2: str,
    ayanamsha: str = "lahiri",
) -> Dict[str, Any]:
    """
    Calculates traditional 36-point Ashtakoot relationship compatibility between two people.
    By tradition, Person 1 (dob1) should be Male and Person 2 (dob2) should be Female for accurate points.

    Returns (JSON):
    - 8 Ashtakoot kutas (total 36 pts): Varna, Vashya, Tara, Yoni, Graha Maitri, Gana, Bhakoot, Nadi
    - Additional kutas: Mahendra, Stree Deergha, Vedha, Rajju (5-group nakshatra durability), BadConstellations, LagnaHouse7, SexEnergy
    - Exception logic: Nadi mitigated by Bhakoot+Rajju, Rajju mitigated by GrahaMaitri+Bhakoot+Tara+Mahendra
    - Kuja Dosha: per-person Mars/Saturn/Rahu/Ketu/Sun analysis in houses 2,4,7,8,12 with dignity-based scoring and compatibility verdict

    Parameters:
        dob1, time1, lat1, lon1, tz1: Birth details for Person 1 (e.g. "1990-04-15", "14:30")
        dob2, time2, lat2, lon2, tz2: Birth details for Person 2
        ayanamsha: One of lahiri (default), lahiri_icrc, true_citra, raman,
            krishnamurti, krishnamurti_vp291, yukteshwar, fagan_bradley.
    """
    try:
        return calculate_compatibility(
            dob1, time1, lat1, lon1, tz1,
            dob2, time2, lat2, lon2, tz2,
            ayanamsha=ayanamsha,
        )
    except Exception as e:
        _raise(e)


@mcp.tool()
def check_muhurtha_tool(
    activity: str,
    date: str,
    time: str,
    lat: float,
    lon: float,
    timezone: str,
    ayanamsha: str = "lahiri",
) -> Dict[str, Any]:
    """
    Check if a date/time is auspicious for a specific activity (electional astrology).

    Evaluates Panchang purity, nakshatra suitability, tithi, weekday, Lagna, and
    activity-specific doshas to determine muhurtha quality. 

    Returns (JSON):
    - `verdict`: "auspicious" / "mixed_favorable" / "mixed" / "inauspicious"
    - `score`: numeric score (positive*10 - negative*15)
    - `positive_factors`, `negative_factors`: specific reasons
    - `panchang_suddhi`: tithi/vara/nakshatra/yoga/karana assessment
    - `marriage_doshas` (marriage only): Sagraha, Shashtashta, Bhrigupta Shatka, Kujaasthama

    Parameters:
        activity: Type of activity — one of 'marriage', 'travel', 'business', 'education', 'house_entry', 'medical'
        date: Date to evaluate as "YYYY-MM-DD"
        time: Time to evaluate as "HH:MM" (24h format)
        lat: Location latitude
        lon: Location longitude
        timezone: IANA timezone string
        ayanamsha: One of lahiri (default), lahiri_icrc, true_citra, raman,
            krishnamurti, krishnamurti_vp291, yukteshwar, fagan_bradley.
    """
    try:
        return check_muhurtha(activity, date, time, lat, lon, timezone,
                              ayanamsha=ayanamsha)
    except Exception as e:
        _raise(e)


@mcp.tool()
def analyze_career_chart(
    dob: str,
    time: str,
    lat: float,
    lon: float,
    timezone: str,
    ayanamsha: str = "lahiri",
) -> Dict[str, Any]:
    """
    Analyze career potential using the 10th house, D10 Dashamsha, and planetary significations.

    Returns (JSON):
    - `tenth_house`: lord, sign, occupants, dignity, D10 sign
    - `d10_indicators`: planet-by-planet D10 placements with career domain significations; `d10_strong` is own sign or exaltation only
    - `d10_strong_planets`: planets meeting that D10 criterion
    - `career_themes`: ranked career domains derived from planetary + sign analysis
    - `strength_factors`: supporting indicators (6th/7th lord connections, etc.); may be empty
    - `interpretation_notes`: caveats for reading the fields, including what an empty `strength_factors` list means

    Parameters:
        dob: Date of birth as "YYYY-MM-DD"
        time: Time of birth as "HH:MM" (24h)
        lat: Birth latitude
        lon: Birth longitude
        timezone: IANA timezone string
        ayanamsha: One of lahiri (default), lahiri_icrc, true_citra, raman,
            krishnamurti, krishnamurti_vp291, yukteshwar, fagan_bradley.
    """
    try:
        return analyze_career(dob, time, lat, lon, timezone,
                              ayanamsha=ayanamsha)
    except Exception as e:
        _raise(e)


def main():
    """Console entry point for `rishi-ai-mcp` command."""
    if len(sys.argv) > 1 and sys.argv[1] == "install":
        raise SystemExit(_install_cli(sys.argv[2:]))
    mcp.run()


if __name__ == "__main__":
    main()
