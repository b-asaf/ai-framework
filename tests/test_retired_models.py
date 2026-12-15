import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RETIRED = ("github-copilot/gpt-6-astra", "github-copilot/gpt-5.6-terra")


class RetiredModels(unittest.TestCase):
    def read(self, relative):
        return (REPO / relative).read_text(encoding="utf-8-sig")

    def test_no_agent_is_assigned_a_retired_model(self):
        profile = json.loads(self.read("execution/profiles/default.json"))["agents"]
        routing = json.loads(self.read("execution/routing.json"))["agent"]
        for label, agents in (("profile", profile), ("routing", routing)):
            for name, entry in agents.items():
                with self.subTest(source=label, agent=name):
                    self.assertNotIn(entry["model"], RETIRED)

    def test_the_decision_names_the_three_agents(self):
        text = self.read("docs/decisions/DEC-034-replace-retired-models.md")
        for agent in ("`architect`", "`refactor-planner`", "`code-reviewer`"):
            with self.subTest(agent=agent):
                self.assertIn(agent, text)


if __name__ == "__main__":
    unittest.main()
