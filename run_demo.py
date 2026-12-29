"""Запуск анализа без браузера с сохранением воспроизводимого JSON-отчёта."""
import argparse
import json
from pathlib import Path
from agents import analyze
from hf_backend import HF_MODES

def main():
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=root / "data/portfolio.json")
    parser.add_argument("--output", type=Path, default=root / "examples/result.json")
    parser.add_argument("--mode", choices=["coordinated", "coordinated_ollama", "demo", "legacy_ollama", "verified", "ollama", *HF_MODES], default="coordinated")
    parser.add_argument("--model", default="qwen2.5:3b")
    parser.add_argument("--adapter", type=Path)
    args = parser.parse_args()
    result = analyze(json.loads(args.input.read_text(encoding="utf-8-sig")), args.mode, args.model, adapter_path=args.adapter)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
    print("Отчет:", args.output)

if __name__ == "__main__":
    main()
