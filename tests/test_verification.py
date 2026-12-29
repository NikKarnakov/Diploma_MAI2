import copy
import json
import unittest
from pathlib import Path
from agents import analyze, check_rows
from planning import build_contexts
from portfolio import resource_tool, schedule_tool, registration_tool, validate

BASE=Path(__file__).resolve().parents[1]
EXT=json.loads((BASE/"data/portfolio_v0.2.1.json").read_text(encoding="utf-8"))
ORIG=json.loads((BASE/"data/portfolio_original.json").read_text(encoding="utf-8"))

class FakeModel:
    """Имитация контракта, не результат реального инференса."""
    def __init__(self):
        self.seen=[]
        self.received_review=[]
    def choose(self,role,contexts):
        self.seen.extend(contexts)
        return [{"id":x["id"],"option_id":x["options"][0]["option_id"],"rationale":"Выбран допустимый вариант."} for x in contexts]
    def review(self,records):
        self.received_review.extend(records)
        return [{"id":x["id"],"verdict":"ok","reason":"Проверка контракта."} for x in records]

class VerificationTests(unittest.TestCase):
    def test_verified_forecast(self):
        before=copy.deepcopy(EXT)
        r=analyze(EXT,"verified")
        self.assertEqual(EXT,before)
        self.assertEqual(r["summary"]["signals"],5)
        self.assertEqual(r["verification_summary"],{"capacity_verified":1,"manual_review":4,"rejected":0,"model_review_flags":0,"excess_before":6,"excess_after":0})
        f={x["resource_id"]:x for x in r["forecast_loads"]}
        self.assertEqual((f["R1"]["before_hours"],f["R1"]["after_hours"],f["R4"]["after_hours"]),(26,20,6))
        self.assertEqual(sum(x["before_hours"] for x in f.values()),sum(x["after_hours"] for x in f.values()))
        i=next(i for i in r["issues"] if i["agent"]=="resources")
        self.assertEqual(i["selected_option"]["project_id"],"P2")
        self.assertEqual(i["selected_option"]["task_id"],"T4")

    def test_original_no_eligible_target(self):
        r=analyze(ORIG,"verified")
        self.assertEqual(r["verification_summary"]["excess_after"],6)
        i=next(i for i in r["issues"] if i["agent"]=="resources")
        self.assertEqual(i["selected_option"]["kind"],"escalate_capacity")
        self.assertEqual(i["verification"]["status"],"manual_review")

    def test_limited_capacity_partial_action(self):
        data=copy.deepcopy(EXT)
        data["resources"][-1]["week_capacity_hours"]=2
        r=analyze(data,"verified")
        self.assertEqual(r["verification_summary"]["excess_after"],4)
        i=next(i for i in r["issues"] if i["agent"]=="resources")
        self.assertEqual(i["verification"]["effect"]["hours"],2)

    def test_shared_target_conflict(self):
        # R1 and R5 cannot both use the same reserve in full.
        data=copy.deepcopy(EXT)
        data["resources"].append({"id":"R5","name":"Ещё один координатор","week_capacity_hours":1})
        t=data["projects"][2]["tasks"][1]
        t.update(resource_id="R5",delegation=[{"resource_id":"R4","max_hours":4}])
        r=analyze(data,"verified")
        self.assertEqual(r["verification_summary"]["rejected"],1)
        self.assertEqual(r["verification_summary"]["excess_before"],10)
        self.assertEqual(r["verification_summary"]["excess_after"],4)
        r4=next(f for f in r["forecast_loads"] if f["resource_id"]=="R4")
        self.assertEqual(r4["after_hours"],6)

    def test_bad_eligibility(self):
        data=copy.deepcopy(EXT)
        data["projects"][1]["tasks"][0]["delegation"][0]["resource_id"]="R1"
        with self.assertRaises(ValueError): validate(data)

    def test_llm_contract_no_template_leak(self):
        fake=FakeModel()
        r=analyze(EXT,"ollama",provider=fake)
        self.assertEqual(r["llm_calls"],10)
        self.assertEqual(len(fake.received_review),5)
        self.assertEqual({x["role"] for x in fake.seen},{"schedule","resources","registration"})
        self.assertTrue(all("action" not in x for x in fake.seen))
        self.assertTrue(all("model_review" in i for i in r["issues"]))
        self.assertEqual(r["verification_summary"]["excess_after"],0)

    def test_unknown_option_rejected(self):
        class Bad(FakeModel):
            def choose(self,role,contexts):
                rows=super().choose(role,contexts)
                if role=="resources": rows[0]["option_id"]="invented"
                return rows
        r=analyze(EXT,"ollama",provider=Bad())
        self.assertEqual(r["verification_summary"]["rejected"],1)
        self.assertEqual(r["verification_summary"]["excess_after"],6)
        self.assertTrue(next(i for i in r["issues"] if i["agent"]=="resources")["fallback"])

    def test_missing_signal_fails(self):
        class Bad(FakeModel):
            def choose(self,role,contexts): return []
        with self.assertRaises(RuntimeError): analyze(EXT,"ollama",provider=Bad())

    def test_reviewer_is_advisory(self):
        class Reviewer(FakeModel):
            def review(self,records):
                return [{"id":i["id"],"verdict":"review","reason":"Нужна проверка."} for i in records]
        r=analyze(EXT,"ollama",provider=Reviewer())
        self.assertEqual(r["verification_summary"]["model_review_flags"],5)
        self.assertEqual(r["verification_summary"]["capacity_verified"],1)
        self.assertEqual(r["verification_summary"]["excess_after"],0)

    def test_bad_resource_limit(self):
        data=copy.deepcopy(EXT)
        data["projects"][1]["tasks"][0]["delegation"][0]["max_hours"]=100
        with self.assertRaises(ValueError): analyze(data,"verified")

    def test_baseline_available(self):
        result=analyze(ORIG,"demo")
        self.assertEqual(result["summary"]["signals"],5)
        self.assertNotIn("verification_summary",result)

    def test_no_signals_no_model_call(self):
        data=copy.deepcopy(EXT)
        for p in data["projects"]:
            p["registered"]=p["registration_target"]
            for t in p["tasks"]:
                t.update(status="done",week_hours=0)
                t.pop("delegation",None)
        r=analyze(data,"ollama",provider=FakeModel())
        self.assertEqual(r["llm_calls"],0)
        self.assertEqual(r["summary"]["signals"],0)

if __name__=="__main__":
    unittest.main()
