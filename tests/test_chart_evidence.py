"""Tests for validate_chart_evidence: host-extracted chart packets.

The validator is pure and stateless: it normalizes a ChartEvidencePacket,
reports capabilities, and flags fatal/warning issues. It never casts a chart.
"""

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dashaflow.nakshatra import get_nakshatra  # noqa: E402

from rishi_ai_mcp import __version__, validate_chart_evidence  # noqa: E402

SIGNS = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]

# (sign, degree string DD-MM-SS) — nakshatra/pada filled from the engine helper.
PLANET_BASE = {
    "Sun": ("Aries", "05-20-17"),
    "Moon": ("Taurus", "10-00-00"),
    "Mars": ("Gemini", "15-30-00"),
    "Mercury": ("Cancer", "20-00-00"),
    "Jupiter": ("Leo", "01-00-00"),
    "Venus": ("Virgo", "25-00-00"),
    "Saturn": ("Libra", "12-15-00"),
    "Rahu": ("Scorpio", "18-00-00"),
    "Ketu": ("Taurus", "18-00-00"),
}


def _with_nak(entry):
    sign, degree_str = entry["sign"], entry["degree"]
    if isinstance(degree_str, str):
        d, m, s = (float(x) for x in degree_str.split("-"))
        deg = d + m / 60 + s / 3600
    else:
        deg = float(degree_str)
    nak = get_nakshatra(SIGNS.index(sign) * 30 + deg)
    entry["nakshatra"] = nak["name"]
    entry["pada"] = nak["pada"]
    return entry


def make_full_packet():
    planets = {}
    for name, (sign, degree) in PLANET_BASE.items():
        planets[name] = _with_nak(
            {"sign": sign, "degree": degree, "status": "read"})
    return {
        "schema_version": "1.0",
        "images": [{"index": 1, "kind": "full_report", "chart_id": "c1"}],
        "ayanamsha": {"variant": "lahiri", "raw_text": "Lahiri",
                      "status": "read"},
        "lagna": _with_nak(
            {"sign": "Aquarius", "degree": "05-20-17", "status": "read"}),
        "planets": planets,
    }


class TestValidateChartEvidence(unittest.TestCase):
    def test_valid_full_packet_returns_normalized_and_capabilities(self):
        result = validate_chart_evidence(make_full_packet())
        self.assertTrue(result["valid"], result["issues"])
        self.assertEqual(result["issues"], [])
        self.assertAlmostEqual(
            result["normalized"]["lagna"]["degree"], 5.338056, places=5)
        self.assertFalse(result["capabilities"]["birth_cast"])
        self.assertTrue(result["capabilities"]["full_planetary_degrees"])
        self.assertTrue(result["capabilities"]["lagna_degree"])
        self.assertTrue(result["capabilities"]["nakshatra_pada"])

    def test_birth_cast_requires_complete_fields_and_preserves_user_source(self):
        packet = make_full_packet()
        packet["birth"] = {
            "date": "1995-12-17", "time": "11:20:46",
            "latitude": 21.1, "longitude": 72.49,
            "timezone": "Asia/Kolkata", "source": {"timezone": "user"},
        }
        result = validate_chart_evidence(packet)
        self.assertTrue(result["capabilities"]["birth_cast"])
        self.assertEqual(
            result["normalized"]["birth"]["source"]["timezone"], "user")
        packet["birth"]["timezone"] = None
        self.assertFalse(
            validate_chart_evidence(packet)["capabilities"]["birth_cast"])

    def test_no_chart_facts_is_fatal_but_no_lagna_packet_is_valid(self):
        result = validate_chart_evidence({"schema_version": "1.0"})
        self.assertFalse(result["valid"])
        self.assertTrue(any(i["severity"] == "fatal" for i in result["issues"]))
        packet = make_full_packet()
        packet.pop("lagna")
        result = validate_chart_evidence(packet)
        self.assertTrue(result["valid"], result["issues"])
        self.assertFalse(result["capabilities"]["lagna_degree"])
        self.assertTrue(result["capabilities"]["full_planetary_degrees"])

    def test_planet_abbreviations_and_degree_strings_normalize(self):
        packet = make_full_packet()
        packet["planets"] = {
            "Su": packet["planets"]["Sun"],
            "Mo": packet["planets"]["Moon"],
            "Ma": packet["planets"]["Mars"],
            "Me": packet["planets"]["Mercury"],
            "Ju": packet["planets"]["Jupiter"],
            "Ve": packet["planets"]["Venus"],
            "Sa": packet["planets"]["Saturn"],
            "Ra": packet["planets"]["Rahu"],
            "Ke": packet["planets"]["Ketu"],
        }
        result = validate_chart_evidence(packet)
        self.assertTrue(result["valid"], result["issues"])
        self.assertIn("Sun", result["normalized"]["planets"])
        self.assertAlmostEqual(
            result["normalized"]["planets"]["Sun"]["degree"],
            5.338056, places=5)

    def test_invalid_schema_returns_fatal_issue_without_exception(self):
        for bad in (None, "not-a-dict", 42, {"schema_version": "9.9"}):
            with self.subTest(bad=bad):
                result = validate_chart_evidence(bad)
                self.assertFalse(result["valid"])
                self.assertTrue(
                    any(i["severity"] == "fatal" for i in result["issues"]))


class TestConsistencyChecks(unittest.TestCase):
    def test_degree_and_sign_inconsistency_is_fatal(self):
        packet = make_full_packet()
        packet["planets"]["Sun"]["degree"] = 31.0
        result = validate_chart_evidence(packet)
        self.assertFalse(result["valid"])
        self.assertIn("DEGREE_OUT_OF_RANGE",
                      [i["code"] for i in result["issues"]])

    def test_nakshatra_pada_mismatch_is_fatal(self):
        packet = make_full_packet()
        packet["planets"]["Sun"]["nakshatra"] = "Ashwini"
        packet["planets"]["Sun"]["pada"] = 1  # Sun is Aries 5.338 -> pada 2
        result = validate_chart_evidence(packet)
        self.assertFalse(result["valid"])
        self.assertIn("NAKSHATRA_MISMATCH",
                      [i["code"] for i in result["issues"]])

    def test_conflicting_page_occupancy_is_fatal(self):
        packet = make_full_packet()
        packet["charts"] = {"d1": {"houses": [
            {"house": 1, "sign": "Aquarius", "planets": ["Sun"]}]}}
        result = validate_chart_evidence(packet)
        self.assertFalse(result["valid"])
        self.assertIn("CONFLICTING_FACTS",
                      [i["code"] for i in result["issues"]])

    def test_unsupported_ayanamsha_is_warning_and_disables_birth_cast(self):
        packet = make_full_packet()
        packet["birth"] = {"date": "1995-12-17", "time": "11:20:46",
                            "latitude": 21.1, "longitude": 72.49,
                            "timezone": "Asia/Kolkata"}
        packet["ayanamsha"] = {"variant": "kp", "raw_text": "KP",
                               "status": "read"}
        result = validate_chart_evidence(packet)
        self.assertTrue(result["valid"], result["issues"])
        self.assertIn("AYANAMSHA_UNSUPPORTED",
                      [i["code"] for i in result["issues"]])
        self.assertFalse(result["capabilities"]["birth_cast"])

    def test_multipage_identity_warning_and_bad_dasha_disables_capability(self):
        packet = make_full_packet()
        packet["images"] = [{"index": 1, "kind": "chart_only"},
                             {"index": 2, "kind": "supporting_table"}]
        result = validate_chart_evidence(packet)
        self.assertIn("IDENTITY_UNVERIFIED",
                      [i["code"] for i in result["issues"]])
        packet["images"][0]["chart_id"] = "c1"
        packet["images"][1]["chart_id"] = "c1"
        packet["dashas"] = {"vimshottari": [
            {"level": 1, "lord": "Venus",
             "start": "1995-12-17", "end": "2015-12-17"},
            {"level": 1, "lord": "Mars",
             "start": "2015-12-17", "end": "2022-12-17"}]}
        result = validate_chart_evidence(packet)
        self.assertIn("DASHA_SEQUENCE_INVALID",
                      [i["code"] for i in result["issues"]])
        self.assertFalse(result["capabilities"]["dashas"]["vimshottari"])

    def test_duplicate_planet_aliases_fatal(self):
        packet = copy.deepcopy(make_full_packet())
        packet["planets"]["Su"] = packet["planets"]["Sun"]
        result = validate_chart_evidence(packet)
        self.assertFalse(result["valid"])
        self.assertIn("DUPLICATE_PLANET",
                      [i["code"] for i in result["issues"]])


class TestFinalReviewFixes(unittest.TestCase):
    def test_printed_but_unresolved_ayanamsha_disables_birth_cast(self):
        packet = make_full_packet()
        packet["birth"] = {"date": "1995-12-17", "time": "11:20:46",
                            "latitude": 21.1, "longitude": 72.49,
                            "timezone": "Asia/Kolkata",
                            "source": {"timezone": "user"}}
        for ayanamsha in (
                {"raw_text": "Chitrapaksha (KP?)", "status": "read"},
                {"variant": "Lahiri?", "raw_text": "Lahiri?", "status": "read"}):
            with self.subTest(ayanamsha=ayanamsha):
                packet["ayanamsha"] = ayanamsha
                result = validate_chart_evidence(packet)
                self.assertFalse(result["capabilities"]["birth_cast"])
                self.assertTrue(any(
                    i["code"].startswith("AYANAMSHA_")
                    for i in result["issues"]))

    def test_junk_dasha_list_disables_vimshottari_capability(self):
        packet = make_full_packet()
        packet["dashas"] = {"vimshottari": ["garbage", 42]}
        result = validate_chart_evidence(packet)
        self.assertFalse(result["capabilities"]["dashas"]["vimshottari"])
        self.assertIn("DASHA_SEQUENCE_INVALID",
                      [i["code"] for i in result["issues"]])

    def test_sign_house_only_packet_has_reduced_capabilities(self):
        packet = make_full_packet()
        for entry in packet["planets"].values():
            entry.pop("degree", None)
            entry.pop("nakshatra", None)
            entry.pop("pada", None)
        packet["lagna"] = {"sign": "Aquarius"}
        packet["charts"] = {"d1": {"houses": [
            {"house": 1, "sign": "Aquarius", "planets": ["Saturn"]},
        ]}}
        # Saturn base fixture is Libra, so align sign to avoid a conflict.
        packet["planets"]["Saturn"]["sign"] = "Aquarius"
        result = validate_chart_evidence(packet)
        self.assertTrue(result["valid"], result["issues"])
        self.assertTrue(result["capabilities"]["sign_house_only"])
        self.assertFalse(result["capabilities"]["dashas"]["vimshottari"])
        self.assertEqual(result["capabilities"]["varga_charts"], ["d1"])


class TestReleaseDocs(unittest.TestCase):
    def test_readme_documents_chart_image_validation(self):
        text = Path("README.md").read_text(encoding="utf-8")
        for literal in ("validate_chart_evidence", "chart image",
                        "image-derived", "1.7.0"):
            self.assertIn(literal, text)

    def test_version_is_1_7_0_and_plugin_pins_match(self):
        self.assertEqual(__version__, "1.7.0")
        self.assertIn("rishi-ai-mcp==1.7.0",
                      Path("plugin/.mcp.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
