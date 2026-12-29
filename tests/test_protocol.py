"""Регрессия: один сигнал на запрос; ID формируется сервером."""
import json
import unittest
from pathlib import Path
from agents import Ollama, analyze, ContractError, parse_choice

DATA=json.loads((Path(__file__).resolve().parents[1]/"data/portfolio_v0.2.1.json").read_text(encoding="utf-8"))

class FakeTransport(Ollama):
    """Тест протокола с имитацией API, не реальный инференс."""
    def __init__(self, bad_first=False, bad_always=False):
        super().__init__("mock")
        self.requests=[]
        self.bad_first=bad_first
        self.bad_always=bad_always

    def _request(self,payload):
        self.requests.append(payload)
        schema=payload["format"]["properties"]
        if "choice" in schema:
            # Ошибка прежней реализации: модель вернула ID вместо номера варианта.
            if self.bad_always or (self.bad_first and len(self.requests)==1):
                content={"id":"S-NEAR-T4","choice":1,"rationale":"Лишний ID."}
            else:
                content={"choice":1,"rationale":"Выбор допустимого варианта."}
        else:
            content={"verdict":"ok","reason":"Проверено в имитации."}
        return {"message":{"content":json.dumps(content,ensure_ascii=False)}}

class ProtocolTests(unittest.TestCase):
    def test_server_bound_id_and_number(self):
        client=FakeTransport()
        result=analyze(DATA,"ollama",provider=client)
        self.assertEqual(result["llm_calls"],10)
        self.assertEqual(result["model_protocol"]["invalid_responses"],0)
        self.assertEqual(result["verification_summary"]["excess_after"],0)
        for payload in client.requests:
            self.assertNotIn("id",payload["format"]["properties"])
            if "choice" in payload["format"]["properties"]:
                self.assertIn("enum",payload["format"]["properties"]["choice"])
                evidence=json.loads(payload["messages"][1]["content"])
                self.assertNotIn("id",evidence)
                self.assertNotIn("option_id",evidence["options"][0])
        self.assertEqual(len(result["issues"]),5)

    def test_retry_after_incorrect_id(self):
        result=analyze(DATA,"ollama",provider=FakeTransport(bad_first=True))
        self.assertEqual(result["llm_calls"],11)
        self.assertEqual(result["model_protocol"]["invalid_responses"],1)
        self.assertEqual(result["model_protocol"]["fallbacks"],0)

    def test_invalid_choice_fails_closed(self):
        result=analyze(DATA,"ollama",provider=FakeTransport(bad_always=True))
        self.assertEqual(result["llm_calls"],15)
        self.assertEqual(result["verification_summary"]["rejected"],5)
        self.assertEqual(result["verification_summary"]["excess_after"],6)
        self.assertEqual(result["model_protocol"]["fallbacks"],5)
        self.assertTrue(all(i["fallback"] for i in result["issues"]))

    def test_bool_or_out_of_range_choice_rejected(self):
        c={"id":"test","options":[{"option_id":"allowed"}]}
        for v in (True,0,2,"1"):
            with self.assertRaises(ContractError):parse_choice({"choice":v,"rationale":"test"},c)

    def test_reviewer_bad_output_is_reported(self):
        class BadReview(FakeTransport):
            def _request(self,payload):
                if "verdict" in payload["format"]["properties"]:
                    return {"message":{"content":json.dumps({"id":"invented","verdict":"ok","reason":"bad"})}}
                return super()._request(payload)
        result=analyze(DATA,"ollama",provider=BadReview())
        self.assertEqual(result["model_protocol"]["fallbacks"],5)
        self.assertEqual(result["verification_summary"]["model_review_flags"],5)
        self.assertEqual(result["verification_summary"]["excess_after"],0)

if __name__=="__main__":
    unittest.main()
