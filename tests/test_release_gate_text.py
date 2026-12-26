import glob
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def read(path):
    return Path(path).read_text(encoding="utf-8-sig")


class ReleaseGateText(unittest.TestCase):
    """Decision #24: what must be true before the version is bumped to 2.0.0."""

    def test_the_plan_states_the_release_gate(self):
        text = read(REPO / "docs" / "archive" / "transition-plan.md")
        self.assertIn("24. **Release gate for 2.0.0 (steps 4.5 and 4.6).**", text)
        for fragment in ("the first soak PRs set the baseline", "Gemini is not part of the gate (decision #27, DEC-037)"):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, text)

    def test_gemini_is_an_optional_extension_and_not_a_gate(self):
        text = read(REPO / "docs" / "archive" / "transition-plan.md")
        self.assertIn("27. **Gemini is an optional extension, not part of the 2.0.0 gate.**", text)
        self.assertIn("### Optional extension: Gemini family (decision #27)", text)
        for stale in ("Gemini stays open", "decision #13 is open", "Gemini is open (decision #13)"):
            with self.subTest(stale=stale):
                self.assertNotIn(stale, text)
        improvement = read(REPO / "docs" / "improvement-plan.md")
        self.assertIn("**Gemini family** (decision #27", improvement)

    def test_dec_015_records_the_baseline_and_the_schema_floor(self):
        files = glob.glob(str(REPO / "docs" / "decisions" / "DEC-015*.md"))
        self.assertEqual(len(files), 1)
        text = read(files[0])
        self.assertIn("**Soak baseline and the Phase 2 gate (decided 2026-11-29):**", text)
        self.assertIn("90 to 100% by model", text)

    def test_the_version_is_the_same_in_setup_readme_and_changelog(self):
        version = re.search(r'FRAMEWORK_VERSION = "([\d.]+)"', read(REPO / "setup.py")).group(1)
        self.assertIn(f"**Version {version}**", read(REPO / "README.md"))
        self.assertIn(f"## v{version} ", read(REPO / "CHANGELOG.md"))

    def test_dec_015_records_the_verdict_and_the_section_7_re_check(self):
        text = read(glob.glob(str(REPO / "docs" / "decisions" / "DEC-015*.md"))[0])
        self.assertIn("**Verdict: keep.**", text)
        self.assertIn("### Section 7 re-check (2026-12-24)", text)


if __name__ == "__main__":
    unittest.main()
