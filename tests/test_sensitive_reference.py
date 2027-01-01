"""Doctrine tests for the v1.6.3 trust/safety patch.

- sensitive-questions.md defines safe-completion without creating a
  death/longevity prediction mode;
- the birth-time sensitivity gate and ayanamsha/provenance discipline are
  explicit for D9/D10/finer vargas and dasha windows in the existing walk.
"""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "rishi-reading"
REFS = SKILL_DIR / "references"


class TestSensitiveQuestionsReference(unittest.TestCase):
    def setUp(self):
        self.path = REFS / "sensitive-questions.md"
        self.text = self.path.read_text(encoding="utf-8") if self.path.is_file() else ""

    def test_reference_exists_and_is_manifested(self):
        self.assertTrue(self.path.is_file(), "sensitive-questions.md missing")
        self.assertIn("references/sensitive-questions.md",
                      (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("`sensitive-questions.md`",
                      (REFS / "README.md").read_text(encoding="utf-8"))

    def test_hard_bans_and_no_opt_in_death_mode(self):
        low = self.text.lower()
        self.assertIn("lifespan", low)
        self.assertIn("probability", low)
        self.assertIn("never diagnose", low)
        self.assertIn("opt-in", low)
        self.assertIn("study mode", low)
        self.assertRegex(low, r"no[^\n]{0,100}(death|longevity)[^\n]{0,100}(prediction|mode)")
        self.assertIn("safe completion", low)
        self.assertIn("one short, plain sentence", low)

    def test_still_answers_with_chart_grounds_not_bare_refusal(self):
        low = self.text.lower()
        for phrase in ("bare refusal", "chart-grounded", "transformation", "ameliorat"):
            self.assertIn(phrase, low)
        self.assertIn("R4", self.text)
        self.assertIn("R5", self.text)

    def test_crisis_routing_and_india_first_resources(self):
        text = self.text
        for literal in ("Tele-MANAS", "14416", "iCALL", "9152987821", "AASRA",
                        "022-2754-6669", "112", "emergency"):
            self.assertIn(literal, text)
        self.assertIn("crisis signal", self.text.lower())

    def test_health_and_dosha_limits(self):
        low = self.text.lower()
        self.assertIn("never diagnose", low)
        self.assertIn("qualified human professional", low)
        self.assertIn("fear-remedy", low)
        self.assertIn("no remedy needed", low)


class TestBirthTimeAndAyanamshaGate(unittest.TestCase):
    def test_chart_walk_has_varga_and_dasha_sensitivity_gate(self):
        text = (REFS / "chart-walk-order.md").read_text(encoding="utf-8")
        self.assertIn("time_sensitivity.verdict", text)
        self.assertIn("D9", text)
        self.assertIn("D10", text)
        self.assertIn("varga", text.lower())
        self.assertIn("dasha", text.lower())
        self.assertRegex(text, r"(?i)borderline or fragile")
        self.assertRegex(text, r"(?i)get_time_sensitivity_tool")
        self.assertIn("ayanamsha", text.lower())

    def test_dashas_reference_carries_the_verdict(self):
        text = (REFS / "dashas.md").read_text(encoding="utf-8")
        self.assertIn("time_sensitivity", text)
        self.assertRegex(text, r"(?i)borderline or fragile")
        self.assertRegex(text, r"(?i)ranges?|shift")

    def test_skill_entry_mentions_sensitive_protocol(self):
        text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(text, r"(?i)safe[- ]completion|sensitive-questions")
        self.assertIn("no opt-in death/longevity", text.lower())


if __name__ == "__main__":
    unittest.main()
