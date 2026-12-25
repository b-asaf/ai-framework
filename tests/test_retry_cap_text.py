import unittest
from pathlib import Path

TEXT = (Path(__file__).resolve().parent.parent / "agents" / "orchestrator.md").read_text(encoding="utf-8")


class RetryCap(unittest.TestCase):
    def test_the_orchestrator_caps_the_fix_loop(self):
        for phrase in ("**Retry cap (Steps 6, 7 and 9).**", "`reviewCycles`", "default 2", "stop: show the developer"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, TEXT)


if __name__ == "__main__":
    unittest.main()
