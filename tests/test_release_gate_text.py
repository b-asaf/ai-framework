import glob
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def read(path):
    return Path(path).read_text(encoding="utf-8-sig")


class ReleaseGateText(unittest.TestCase):
    """Decision #24: what must be true before the version is bumped to 2.0.0."""

    def test_the_plan_states_the_release_gate(self):
        text = read(REPO / "docs" / "transition-plan.md")
        self.assertIn("24. **Release gate for 2.0.0 (steps 4.5 and 4.6).**", text)
        for fragment in ("the first soak PRs set the baseline", "Gemini stays open (decision #13)", "no waiver is recorded"):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, text)

    def test_dec_015_records_the_baseline_and_the_schema_floor(self):
        files = glob.glob(str(REPO / "docs" / "decisions" / "DEC-015*.md"))
        self.assertEqual(len(files), 1)
        text = read(files[0])
        self.assertIn("**Soak baseline and the Phase 2 gate (decided 2026-11-29):**", text)
        self.assertIn("90 to 100% by model", text)

    def test_the_version_is_not_bumped_before_the_gate_is_met(self):
        setup = read(REPO / "setup.py")
        self.assertIn('FRAMEWORK_VERSION = "1.9.0"', setup)


if __name__ == "__main__":
    unittest.main()
