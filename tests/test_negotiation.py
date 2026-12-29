"""Проверка протокола согласования, формальных ограничений и API-контракта."""
from copy import deepcopy
from pathlib import Path
import json
import unittest
from agents import analyze
from negotiation import NegotiationOllama, MAX_ROUNDS

ROOT=Path(__file__).resolve().parents[1]
def data(name="portfolio"):
    return json.loads((ROOT/"data"/(name+".json")).read_text(encoding="utf-8"))

class MockTransport(NegotiationOllama):
    def __init__(self, bad_feedback=False, disagree=False):
        super().__init__("mock")
        self.requests=[]
        self.bad_feedback=bad_feedback
        self.disagree=disagree
    def _request(self,payload):
        self.requests.append(payload)
        props=payload["format"]["properties"]
        evidence=json.loads(payload["messages"][1]["content"])
        if "choice" in props:
            choice=next((x["choice"] for x in evidence["options"] if x["kind"]=="escalate_capacity"),1)
            raw={"choice":choice,"rationale":"Предварительное предложение."}
        elif props["verdict"].get("enum")==["support","concern"]:
            raw={"verdict":"concern" if self.disagree or evidence["schedule_check"]["status"]!="pass" else "support","reason":"Проверка имитатором."}
            if self.bad_feedback:
                raw["unknown"]="Нарушение контракта."
        else:
            raw={"verdict":"ok","reason":"Имитация рецензирования."}
        return {"message":{"content":json.dumps(raw,ensure_ascii=False)}}

class NegotiationTests(unittest.TestCase):
    def test_two_rounds_and_message_sequence(self):
        d=data();copy=deepcopy(d);r=analyze(d)
        self.assertEqual(d,copy)
        self.assertEqual(r["version"],"0.3")
        self.assertEqual(r["llm_calls"],0)
        c=r["negotiation_cases"][0]
        self.assertEqual(c["initial_option"]["to_resource"],"R4")
        self.assertEqual(c["final_option"]["to_resource"],"R5")
        self.assertEqual([x["decision"] for x in c["rounds"]],["revise","accept"])
        self.assertEqual([x["schedule_check"]["status"] for x in c["rounds"]],["blocked","pass"])
        self.assertEqual(c["outcome"],"agreement")
        self.assertEqual(len(r["messages"]),9)
        for msg in r["messages"]:
            parent=msg["content"].get("in_reply_to")
            if parent:
                self.assertLess(parent,msg["sequence"])
                self.assertEqual(r["messages"][parent-1]["signal_id"],msg["signal_id"])
        self.assertEqual(r["verification_summary"]["excess_after"],0)
        self.assertEqual(sum(f["before_hours"] for f in r["forecast_loads"]),sum(f["after_hours"] for f in r["forecast_loads"]))
        f={x["resource_id"]:x for x in r["forecast_loads"]}
        self.assertEqual(f["R4"]["after_hours"],0)
        self.assertEqual(f["R5"]["after_hours"],6)

    def test_only_late_reserve(self):
        r=analyze(data("portfolio_blocked"))
        self.assertEqual(r["negotiation_cases"][0]["outcome"],"manual")
        self.assertEqual(r["verification_summary"]["excess_after"],6)
        self.assertEqual(r["forecast_loads"],[{**x,"after_hours":x["before_hours"],"excess_after":x["excess_before"]} for x in r["forecast_loads"]])

    def test_missing_date_not_passed(self):
        r=analyze(data("portfolio_v0.2.1"))
        self.assertEqual(r["negotiation_cases"][0]["rounds"][0]["schedule_check"]["status"],"uncertain")
        self.assertEqual(r["verification_summary"]["excess_after"],6)

    def test_only_timely_reserve(self):
        r=analyze(data("portfolio_on_time"))
        self.assertEqual(r["negotiation_summary"]["rounds"],1)
        self.assertEqual(r["negotiation_summary"]["changed_actions"],0)
        self.assertEqual(r["verification_summary"]["excess_after"],0)

    def test_round_limit(self):
        d=data();t=d["projects"][1]["tasks"][0]
        t["delegation"][1]["confirmed_ready_by"]="2026-03-22"
        d["resources"].append({"id":"R6","name":"Третий резерв","week_capacity_hours":8})
        t["delegation"].append({"resource_id":"R6","max_hours":6,"confirmed_ready_by":"2026-03-18"})
        r=analyze(d)
        self.assertEqual(r["negotiation_summary"]["rounds"],MAX_ROUNDS)
        self.assertEqual(r["negotiation_summary"]["manual_cases"],1)
        self.assertEqual(r["verification_summary"]["excess_after"],6)

    def test_invalid_commitment(self):
        d=data();d["projects"][1]["tasks"][0]["delegation"][0]["confirmed_ready_by"]="bad"
        with self.assertRaises(ValueError):analyze(d)

    def test_old_baseline_same_input(self):
        r=analyze(data(),"verified")
        self.assertEqual(r["issues"][0]["selected_option"]["to_resource"],"R4")
        self.assertEqual(r["verification_summary"]["excess_after"],0)
        self.assertNotIn("negotiation_cases",r)

    def test_no_candidates(self):
        d=data();d["projects"][1]["tasks"][0]["delegation"]=[]
        r=analyze(d)
        self.assertEqual(r["negotiation_summary"]["rounds"],0)
        self.assertEqual(r["negotiation_summary"]["manual_cases"],1)
        self.assertEqual(r["verification_summary"]["excess_after"],6)

    def test_llm_response_receives_other_role(self):
        m=MockTransport();r=analyze(data(),"coordinated_ollama",provider=m)
        self.assertEqual(r["initial_llm_calls"],5)
        self.assertEqual(r["llm_calls"],14)
        self.assertEqual(r["negotiation_cases"][0]["initial_option"]["kind"],"escalate_capacity")
        self.assertEqual(r["negotiation_cases"][0]["final_option"]["to_resource"],"R5")
        resource_requests=[json.loads(p["messages"][1]["content"]) for p in m.requests if "Получено замечание агента сроков" in p["messages"][0]["content"]]
        self.assertEqual(len(resource_requests),2)
        self.assertEqual(resource_requests[0]["received_from_schedule"]["advice"]["verdict"],"concern")
        self.assertEqual(resource_requests[1]["received_from_schedule"]["advice"]["verdict"],"support")
        self.assertEqual(r["verification_summary"]["excess_after"],0)

    def test_advisory_disagreement_is_not_consensus(self):
        r=analyze(data(),"coordinated_ollama",provider=MockTransport(disagree=True))
        self.assertEqual(r["negotiation_summary"]["agreements"],0)
        self.assertEqual(r["negotiation_summary"]["policy_arbitrations"],1)
        self.assertEqual(r["negotiation_cases"][0]["rounds"][-1]["decision"],"accept_with_disagreement")
        self.assertEqual(r["verification_summary"]["excess_after"],0)

    def test_feedback_contract_retry_and_fallback(self):
        r=analyze(data(),"coordinated_ollama",provider=MockTransport(bad_feedback=True))
        self.assertEqual(r["llm_calls"],18)
        self.assertEqual(r["model_protocol"]["invalid_responses"],8)
        self.assertEqual(r["model_protocol"]["fallbacks"],4)
        self.assertEqual(r["negotiation_summary"]["policy_arbitrations"],1)
        self.assertEqual(r["negotiation_cases"][0]["rounds"][0]["decision"],"revise")

if __name__=="__main__":
    unittest.main()
