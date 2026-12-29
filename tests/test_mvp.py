import copy
import json
import unittest
from pathlib import Path
from legacy import analyze, check_recommendations

SAMPLE = json.loads((Path(__file__).resolve().parents[1] / "data/portfolio_original.json").read_text(encoding="utf-8"))
EXPECTED = {"S-OVER-T1", "S-NEAR-T2", "S-NEAR-T4", "R-OVER-R1", "N-LOW-P1"}

class Tests(unittest.TestCase):
    def test_expected_signals(self):
        result = analyze(SAMPLE)
        self.assertEqual({i["id"] for i in result["issues"]}, EXPECTED)
        self.assertEqual(result["summary"], {"projects": 3, "tasks": 8, "signals": 5, "high": 2, "cross_project": 1})
        self.assertEqual(result["llm_calls"], 0)

    def test_resource_conflict(self):
        result = analyze(SAMPLE)
        resource = next(i for i in result["issues"] if i["id"] == "R-OVER-R1")
        self.assertEqual(resource["evidence"]["excess_hours"], 6)
        self.assertEqual(resource["project_ids"], ["P1", "P2"])

    def test_completion_and_capacity(self):
        data = copy.deepcopy(SAMPLE)
        data["projects"][0]["tasks"][0].update(status="done", week_hours=0)
        ids = {i["id"] for i in analyze(data)["issues"]}
        self.assertNotIn("S-OVER-T1", ids)
        self.assertNotIn("R-OVER-R1", ids)

    def test_missing_resource(self):
        data = copy.deepcopy(SAMPLE)
        data["projects"][0]["tasks"][0]["resource_id"] = "missing"
        with self.assertRaises(ValueError):
            analyze(data)

    def test_no_signals(self):
        data = copy.deepcopy(SAMPLE)
        for p in data["projects"]:
            p["registered"] = p["registration_target"]
            for t in p["tasks"]:
                t.update(status="done", week_hours=0)
        self.assertEqual(analyze(data)["summary"]["signals"], 0)

    def test_invalid_llm_ids(self):
        with self.assertRaises(ValueError):
            check_recommendations([{"id":"invented","action":"test"}], [{"id":"valid"}])

    def test_llm_contract_mock(self):
        class Fake:
            def recommendations(self, role, issues):
                return {i["id"]: "Проверить ситуацию с руководителем." for i in issues}
        result = analyze(SAMPLE, mode="ollama", provider=Fake())
        self.assertEqual(result["llm_calls"], 3)
        self.assertEqual({i["id"] for i in result["issues"]}, EXPECTED)
        self.assertTrue(all(i["action_origin"] == "ollama" for i in result["issues"]))

    def test_due_today_and_exact_threshold(self):
        data = copy.deepcopy(SAMPLE)
        p = data["projects"][0]
        p["tasks"][0]["due"] = data["as_of"]
        p["registered"] = 84
        ids = {i["id"] for i in analyze(data)["issues"]}
        self.assertIn("S-NEAR-T1", ids)
        self.assertNotIn("N-LOW-P1", ids)

if __name__ == "__main__":
    unittest.main()
