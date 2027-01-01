"""Doctrine tests for chart-image intake in the rishi-reading skill."""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "rishi-reading"
REFS = SKILL_DIR / "references"
SKILL_MD = SKILL_DIR / "SKILL.md"


class TestChartImageSkill(unittest.TestCase):
    def test_reference_exists_and_lists_schema_contract(self):
        text = (REFS / "chart-image-input.md").read_text(encoding="utf-8")
        for literal in ("Chart Evidence Packet", "validate_chart_evidence",
                        "schema_version", "birth_cast",
                        "image-derived provenance", "Chart readback",
                        "never fill missing"):
            self.assertIn(literal, text)

    def test_skill_manifest_lists_new_reference(self):
        text = SKILL_MD.read_text(encoding="utf-8")
        self.assertIn("references/chart-image-input.md", text)
        self.assertIn("validate_chart_evidence", text)

    def test_two_path_routing_and_no_invention_rules(self):
        text = (REFS / "chart-image-input.md").read_text(
            encoding="utf-8").lower()
        for phrase in ("birth-details path", "image-evidence path",
                       "never transcribe redacted", "unsupported or ambiguous",
                       "identity-unverified", "no lagna",
                       "image was not engine-cast"):
            self.assertIn(phrase, text)


class TestContractAndAuditAlignment(unittest.TestCase):
    def test_contract_addendum_rules_present(self):
        contract = (SKILL_DIR / "contract.md").read_text(
            encoding="utf-8").lower()
        for phrase in ("image-derived readings", "validate_chart_evidence",
                       "not engine casts", "image-derived provenance",
                       "withhold or flag", "r4 bans"):
            self.assertIn(phrase, contract)

    def test_audit_and_hook_allow_validator_path(self):
        audit = (REFS / "audit-checklist.md").read_text(
            encoding="utf-8").lower()
        for phrase in ("image-derived", "validator result",
                       "capabilities respected", "image source",
                       "no engine/recast claims"):
            self.assertIn(phrase, audit)
        reminder = (ROOT / "packaging" / "hooks" / "reminder.txt").read_text(
            encoding="utf-8")
        self.assertIn("validate_chart_evidence", reminder)
        self.assertIn("cast_vedic_chart", reminder)
        for path in ("AGENTS.md", "system_prompt.md"):
            text = (ROOT / path).read_text(encoding="utf-8").lower()
            self.assertIn("validate_chart_evidence", text)


if __name__ == "__main__":
    unittest.main()
