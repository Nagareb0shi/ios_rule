import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from preview import AFTER, BEFORE, preview


class PreviewTest(unittest.TestCase):
    def test_demo_reports_added_and_removed(self):
        report = preview(BEFORE, AFTER)
        for part in ("Added: 1", "Removed: 1", "-DOMAIN,old.example",
                     "+DOMAIN-SUFFIX,new.example"):
            self.assertIn(part, report)

    def test_comments_blank_lines_and_exact_duplicates_are_ignored(self):
        same = "\n# different timestamp\n  DOMAIN,alpha.example\n\nDOMAIN,old.example\nDOMAIN,old.example"
        self.assertEqual(preview(BEFORE, same), "No effective rule changes.\n")

    def test_reordering_is_not_sorted_away(self):
        report = preview(BEFORE, "DOMAIN,old.example\nDOMAIN,alpha.example\n")
        for part in ("Added: 0", "Removed: 0", "order of retained rules changed: yes"):
            self.assertIn(part, report)

    def test_inserting_a_rule_does_not_reorder_retained_rules(self):
        report = preview(BEFORE, "DOMAIN,new.example\n" + BEFORE)
        self.assertIn("order of retained rules changed: no", report)

    def test_invalid_or_empty_candidate_is_rejected(self):
        for candidate in ("<html>404</html>", "// no rules", "DOMAIN,"):
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                preview(BEFORE, candidate)

    def test_cli_demo_and_bad_file(self):
        cli = [sys.executable, str(Path(__file__).with_name("preview.py"))]
        demo = subprocess.run(cli, capture_output=True, text=True, check=True)
        self.assertIn("Added: 1", demo.stdout)
        with tempfile.TemporaryDirectory() as tmp:
            old = Path(tmp) / "old.list"
            new = Path(tmp) / "new.list"
            old.write_text(BEFORE, encoding="utf-8")
            new.write_text("<html>404</html>", encoding="utf-8")
            result = subprocess.run(cli + [str(old), str(new)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
