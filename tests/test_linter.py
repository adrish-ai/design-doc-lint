import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from design_doc_lint.formatters import format_sarif
from design_doc_lint.parser import parse_markdown
from design_doc_lint.presets import get_preset
from design_doc_lint.rules import run_rules


class TestDesignDocLint(unittest.TestCase):
    def test_good_rfc_passes_strictly(self):
        good = (ROOT / "examples" / "good-rate-limiter-rfc.md").read_text(encoding="utf-8")
        doc = parse_markdown(good, path="examples/good-rate-limiter-rfc.md")
        findings = run_rules(doc, get_preset("google-design-doc"))
        self.assertEqual(findings, [])

    def test_flawed_rfc_catches_all_core_defects(self):
        bad = (ROOT / "examples" / "flawed-rfc.md").read_text(encoding="utf-8")
        doc = parse_markdown(bad, path="examples/flawed-rfc.md")
        findings = run_rules(doc, get_preset("google-design-doc"))
        rule_ids = {f.rule_id for f in findings}
        self.assertIn("R001", rule_ids)  # Missing required sections
        self.assertIn("R002", rule_ids)  # Unquantified weasel words
        self.assertIn("R003", rule_ids)  # Invalid Mermaid header + unbalanced bracket
        self.assertIn("R004", rule_ids)  # 50k QPS * 4KB = ~1638 Mbps vs stated 5 Mbps!
        self.assertIn("R005", rule_ids)  # Missing author/status frontmatter
        self.assertIn("R006", rule_ids)  # TBD in non-draft doc

    def test_sarif_output_is_valid_2_1_0(self):
        bad = (ROOT / "examples" / "flawed-rfc.md").read_text(encoding="utf-8")
        doc = parse_markdown(bad, path="examples/flawed-rfc.md")
        findings = run_rules(doc, get_preset("google-design-doc"))
        sarif = json.loads(format_sarif(findings))
        self.assertEqual(sarif["version"], "2.1.0")
        self.assertGreater(len(sarif["runs"][0]["results"]), 4)

    def test_cli_exit_codes_and_json_mode(self):
        env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONUTF8": "1"}
        p_ok = subprocess.run(
            [sys.executable, "-m", "design_doc_lint.cli", str(ROOT / "examples" / "good-rate-limiter-rfc.md"), "--strict"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(p_ok.returncode, 0, p_ok.stdout + p_ok.stderr)

        p_bad = subprocess.run(
            [sys.executable, "-m", "design_doc_lint.cli", str(ROOT / "examples" / "flawed-rfc.md"), "--format", "json"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(p_bad.returncode, 1)
        data = json.loads(p_bad.stdout)
        self.assertGreater(data["summary"]["errors"], 0)
        self.assertGreater(data["summary"]["warnings"], 0)


if __name__ == "__main__":
    unittest.main()
