"""DEC-061: a phase change only moves a work item forward and never closes it."""
import importlib.util
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "provider_write", Path(__file__).resolve().parents[1] / "scripts" / "provider-write.py")
pw = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pw)

STORY = {"New": "Proposed", "Active": "InProgress", "Resolved": "Resolved", "Closed": "Completed"}
TASK = {"New": "Proposed", "Active": "InProgress", "Closed": "Completed"}
REVIEWED = {"New": "Proposed", "Active": "InProgress", "In Review": "InProgress", "Resolved": "Resolved"}


class PhaseStateTest(unittest.TestCase):
    def test_each_phase(self) -> None:
        cases = [(STORY, "New", "started", "Active"), (STORY, "Resolved", "started", "Resolved"),
                 (STORY, "Closed", "started", "Closed"), (STORY, "Active", "review", "Resolved"),
                 (STORY, "Closed", "review", "Closed"), (TASK, "Active", "review", "Active"),
                 (REVIEWED, "Active", "review", "In Review")]
        for states, current, phase, expected in cases:
            with self.subTest(current=current, phase=phase):
                self.assertEqual(pw.phase_state(states, current, phase), expected)


if __name__ == "__main__":
    unittest.main()
