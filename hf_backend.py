"""Локальный inference HF/PEFT. Не импортирует ML-библиотеки до первого запроса."""
from contextlib import nullcontext
import hashlib
import json
import os
from pathlib import Path
from threading import RLock
import time

from independent_agents import ContractError
from negotiation import NegotiationOllama

MODEL_ID = "Qwen/Qwen2.5-3B-Instruct"
REVISION = "aa8e72537993ba99e69dfaafa59ed015b17504d1"
HF_MODES = ("coordinated_hf", "coordinated_qlora")
NEGOTIATION_PHASES = {"negotiation_schedule", "negotiation_resources"}
MAX_NEW_TOKENS = 160
MAX_CONTEXT = 4096  # Системный предел; тестовая выборка использовала 1280.
SEED = 42

def default_adapter():
    return Path(os.environ.get("EDU_PORTFOLIO_ADAPTER") or
                Path.home() / "edu_portfolio_training" / "training_results" /
                "neg_qlora_v1" / "best_adapter")

class LocalRuntime:
    """Одна копия базовой модели на GPU, один адаптер; генерации сериализованы."""
    def __init__(self):
        self.lock = RLock()
        self.model = None
        self.adapter = None
        self.adapter_sha256 = None

    def _load_base(self):
        if self.model is not None:
            return
        try:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
        except ImportError as e:
            raise RuntimeError("Transformers: запусти app.py через Python из обучающей .venv (см. README).") from e
        if not torch.cuda.is_available():
            raise RuntimeError("Transformers: CUDA недоступна в этом Python. Проверь обучающую .venv.")
        if not torch.cuda.is_bf16_supported():
            raise RuntimeError("Для воспроизведения эксперимента требуется поддержка BF16.")
        torch.manual_seed(SEED)
        try:
            tok = AutoTokenizer.from_pretrained(MODEL_ID, revision=REVISION, local_files_only=True)
            quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                      bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.bfloat16)
            model = AutoModelForCausalLM.from_pretrained(
                MODEL_ID, revision=REVISION, local_files_only=True, quantization_config=quant,
                device_map={"": 0}, dtype=torch.bfloat16)
            model.eval()
        except (OSError, ValueError, ImportError, RuntimeError) as e:
            raise RuntimeError(f"Transformers: не удалось загрузить локальную модель {MODEL_ID}. Проверь кэш и свободную память GPU: {e}") from e
        self.torch, self.tokenizer, self.model = torch, tok, model

    def _load_adapter(self, adapter_path):
        path = Path(adapter_path).expanduser().resolve()
        if self.adapter is not None:
            if self.adapter == path:
                return
            raise RuntimeError("Другой адаптер уже загружен. Перезапусти приложение.")
        config_file = path / "adapter_config.json"
        weights = path / "adapter_model.safetensors"
        if not config_file.is_file() or not weights.is_file():
            raise RuntimeError(f"Не найден обученный адаптер: {path}. Укажи --adapter с путём к best_adapter.")
        try:
            config = json.loads(config_file.read_text(encoding="utf-8"))
            if config.get("base_model_name_or_path") != MODEL_ID:
                raise RuntimeError("Адаптер обучен для другой базовой модели.")
            if config.get("revision") not in (None, REVISION):
                raise RuntimeError("Ревизия базовой модели не совпадает с экспериментом.")
            if config.get("peft_type") != "LORA" or config.get("r") != 8:
                raise RuntimeError("Ожидается LoRA-адаптер ранга 8 из проведённого эксперимента.")
            from peft import PeftModel
            digest = hashlib.sha256(weights.read_bytes()).hexdigest()
            model = PeftModel.from_pretrained(self.model, str(path), is_trainable=False,
                                              local_files_only=True)
            model.eval()
        except (OSError, ValueError, ImportError, RuntimeError) as e:
            raise RuntimeError(f"Не удалось подключить PEFT-адаптер: {e}") from e
        self.model, self.adapter, self.adapter_sha256 = model, path, digest

    def prepare(self, adapter_path=None):
        """Явная проверка адаптера до анализа: отсутствие не маскируется."""
        with self.lock:
            self._load_base()
            if adapter_path is not None:
                self._load_adapter(adapter_path)
            return self.adapter_sha256 if adapter_path is not None else None

    def generate(self, prompt, evidence, *, adapter_path=None, use_adapter=False):
        with self.lock:
            self._load_base()
            if use_adapter:
                if adapter_path is None:
                    raise RuntimeError("Не задан путь к адаптеру.")
                self._load_adapter(adapter_path)
            tok, torch = self.tokenizer, self.torch
            messages = [{"role": "system", "content": prompt},
                        {"role": "user", "content": json.dumps(evidence, ensure_ascii=False)}]
            rendered = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            inputs = tok(rendered, return_tensors="pt", add_special_tokens=False)
            n = inputs["input_ids"].shape[-1]
            if n + MAX_NEW_TOKENS > MAX_CONTEXT:
                raise RuntimeError(f"Контекст {n} + {MAX_NEW_TOKENS} токенов превышает предел {MAX_CONTEXT}. Данные не обрезаны.")
            inputs = {k: v.to("cuda:0") for k, v in inputs.items()}
            scope = self.model.disable_adapter() if self.adapter is not None and not use_adapter else nullcontext()
            t0 = time.perf_counter()
            try:
                with scope, torch.inference_mode():
                    output = self.model.generate(
                        **inputs, do_sample=False, max_new_tokens=MAX_NEW_TOKENS,
                        pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id,
                        use_cache=True)
                answer_ids = output[0, n:]
                raw = tok.decode(answer_ids, skip_special_tokens=True).strip()
            except RuntimeError as e:
                raise RuntimeError(f"Ошибка локального инференса (CUDA/память): {e}") from e
            return raw, {"input_tokens": n, "output_tokens": len(answer_ids),
                         "elapsed_ms": round((time.perf_counter() - t0) * 1000, 2)}

RUNTIME = LocalRuntime()

class HFNegotiationClient(NegotiationOllama):
    """Тот же протокол/промпты, иной локальный transport; LoRA только для двух ролей."""
    def __init__(self, adapted=False, adapter_path=None, runtime=None):
        super().__init__(MODEL_ID)
        self.adapted = adapted
        self.adapter_path = Path(adapter_path) if adapter_path is not None else default_adapter()
        self.runtime = RUNTIME if runtime is None else runtime
        self.phase = None
        self.signal_id = None
        self.generation_trace = []
        self.preparation_ms = None
        self.adapter_sha256 = None

    def prepare(self):
        t0 = time.perf_counter()
        self.adapter_sha256 = self.runtime.prepare(self.adapter_path if self.adapted else None)
        self.preparation_ms = round((time.perf_counter() - t0) * 1000, 2)

    def _ask(self, phase, signal_id, prompt, evidence, schema, decode, fallback):
        self.phase, self.signal_id = phase, signal_id
        try:
            return super()._ask(phase, signal_id, prompt, evidence, schema, decode, fallback)
        finally:
            self.phase, self.signal_id = None, None

    def call(self, prompt, evidence, schema):
        active = self.adapted and self.phase in NEGOTIATION_PHASES
        self.calls += 1
        raw, stats = self.runtime.generate(prompt, evidence, adapter_path=self.adapter_path if active else None,
                                           use_adapter=active)
        self.generation_trace.append({"call": self.calls, "phase": self.phase, "signal_id": self.signal_id,
                                      "weights": "adapter" if active else "base", **stats})
        try:
            return json.loads(raw)
        except (TypeError, ValueError) as e:
            raise ContractError("Transformers: модель не вернула корректный JSON-объект") from e

    def metadata(self):
        adapter_calls = sum(x["weights"] == "adapter" for x in self.generation_trace)
        return {"backend": "transformers", "model_revision": REVISION,
                "adapter_enabled_for_negotiation": self.adapted,
                "adapter_sha256": self.adapter_sha256,
                "adapter_calls": adapter_calls, "base_calls": len(self.generation_trace) - adapter_calls,
                "preparation_ms": self.preparation_ms,
                "decoding": "greedy, no JSON grammar",
                "quantization": "4-bit NF4 with double quantization, BF16",
                "seed": SEED, "max_context_tokens": MAX_CONTEXT, "max_new_tokens": MAX_NEW_TOKENS,
                "generations": self.generation_trace}
