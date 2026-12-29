"""Guard for DEC-058: the lookup that AGENTS.md Check 1 forbids is refused, not only described."""
import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


class StackLookupPermissionTest(unittest.TestCase):
    def test_glob_for_stack_md_is_denied(self) -> None:
        config = json.loads((REPO / "opencode.json").read_text(encoding="utf-8"))
        rules = config["permission"]["glob"]
        self.assertEqual(rules["*stack.md*"], "deny")
        self.assertEqual(list(rules)[-1], "*stack.md*", "the last matching rule wins")


if __name__ == "__main__":
    unittest.main()
