"""Проверки маршрутизации и протокола без установленного GPU/torch."""
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from agents import analyze
from hf_backend import HFNegotiationClient, MODEL_ID

ROOT = Path(__file__).resolve().parents[1]
def data(name="portfolio"):
    return json.loads((ROOT / "data" / (name + ".json")).read_text(encoding="utf-8"))

class FakeRuntime:
    def __init__(self, corrupt=False):
        self.calls = []
        self.prepared = []
        self.corrupt = corrupt
    def prepare(self, path):
        self.prepared.append(path)
        return "mock_hash" if path is not None else None
    def generate(self, prompt, evidence, *, adapter_path, use_adapter):
        self.calls.append((prompt, evidence, adapter_path, use_adapter))
        if "options" in evidence:
            reply = {"choice":1, "rationale":"Тестовый выбор."}
        elif "schedule_check" in evidence:
            role = "schedule" if "Ты агент сроков." in prompt else "resources"
            ok = evidence["schedule_check"]["status"] == "pass"
            if role == "resources":
                ok = ok and evidence["capacity_check"]["status"] == "capacity_verified"
            reply = {"verdict":"support" if ok else "concern", "reason":"Тест формальной проверки."}
            if self.corrupt:
                return "bad output", {"input_tokens":100, "output_tokens":5, "elapsed_ms":1}
        else:
            reply = {"verdict":"ok", "reason":"Тестовая рецензия."}
        return json.dumps(reply, ensure_ascii=False), {"input_tokens":100, "output_tokens":5, "elapsed_ms":1}

class HFTests(TestCase):
    def run_mock(self, mode, corrupt=False, name="portfolio"):
        runtime = FakeRuntime(corrupt)
        client = HFNegotiationClient(mode=="coordinated_qlora", "fake/best_adapter", runtime)
        result = analyze(data(name), mode, provider=client)
        return result, runtime

    def test_adapter_only_negotiation(self):
        r, rt = self.run_mock("coordinated_qlora")
        self.assertEqual(r["version"], "0.4")
        self.assertEqual(r["model"], MODEL_ID)
        self.assertEqual(r["llm_calls"], 14)
        self.assertEqual(r["inference"]["base_calls"], 10)
        self.assertEqual(r["inference"]["adapter_calls"], 4)
        self.assertEqual(r["inference"]["adapter_sha256"], "mock_hash")
        self.assertEqual(r["negotiation_summary"]["agreements"], 1)
        self.assertEqual(r["verification_summary"]["excess_after"], 0)
        self.assertEqual([x["phase"] for x in r["inference"]["generations"] if x["weights"] == "adapter"],
                         ["negotiation_schedule","negotiation_resources"]*2)
        self.assertEqual([x[2] is not None for x in rt.calls], [x[3] for x in rt.calls])

    def test_baseline_never_uses_adapter(self):
        r, rt = self.run_mock("coordinated_hf")
        self.assertEqual(r["inference"]["base_calls"], 14)
        self.assertEqual(r["inference"]["adapter_calls"], 0)
        self.assertIsNone(r["inference"]["adapter_sha256"])
        self.assertEqual(rt.prepared, [None])
        self.assertFalse(any(x[3] for x in rt.calls))

    def test_prompt_parity(self):
        _, old = self.run_mock("coordinated_hf")
        _, new = self.run_mock("coordinated_qlora")
        self.assertEqual([x[:2] for x in old.calls], [x[:2] for x in new.calls])

    def test_bad_json_retries_in_same_phase_and_fallback(self):
        r, _ = self.run_mock("coordinated_qlora", True)
        self.assertEqual(r["inference"]["adapter_calls"], 8)
        self.assertEqual(r["inference"]["base_calls"], 10)
        self.assertEqual(r["llm_calls"], 18)
        self.assertEqual(r["model_protocol"]["fallbacks"], 4)
        self.assertEqual(r["negotiation_summary"]["policy_arbitrations"], 1)
        self.assertEqual(r["negotiation_summary"]["agreements"], 0)

    def test_load_failure_not_hidden(self):
        rt = FakeRuntime()
        client = HFNegotiationClient(True, "missing", rt)
        with patch.object(rt, "prepare", side_effect=RuntimeError("Адаптер отсутствует")):
            with self.assertRaisesRegex(RuntimeError, "Адаптер отсутствует"):
                analyze(data(), "coordinated_qlora", provider=client)

    def test_blocked_stays_blocked(self):
        r, _ = self.run_mock("coordinated_qlora", name="portfolio_blocked")
        self.assertEqual(r["inference"]["adapter_calls"], 2)
        self.assertEqual(r["verification_summary"]["excess_after"], 6)
        self.assertEqual(r["negotiation_summary"]["manual_cases"], 1)
