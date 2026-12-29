"""Дополнительная проверка отрисовки интерфейса на имитации DOM.
Требует Node.js только при запуске этого файла, не для приложения.
"""
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from agents import analyze
from portfolio import resource_tool
from test_hf_backend import FakeRuntime
from hf_backend import HFNegotiationClient


def main():
    node = shutil.which("node")
    if not node:
        raise SystemExit("Для дополнительной проверки нужен Node.js. Для приложения он не требуется.")
    fixtures = []
    for path in sorted((ROOT / "data").glob("*.json")):
        p = json.loads(path.read_text(encoding="utf-8"))
        for mode in ("coordinated", "verified", "demo"):
            fixtures.append({"name": path.name + " " + mode, "portfolio": p,
                             "preview": {"loads": resource_tool(p)[1]}, "result": analyze(p, mode)})
    p = json.loads((ROOT / "data/portfolio.json").read_text(encoding="utf-8"))
    for mode in ("coordinated_hf", "coordinated_qlora"):
        for corrupt in (False, True):
            model = HFNegotiationClient(mode == "coordinated_qlora", "fake/best_adapter", FakeRuntime(corrupt))
            fixtures.append({"name": mode + " mock " + str(corrupt), "portfolio": p,
                             "preview": {"loads": resource_tool(p)[1]}, "result": analyze(p, mode, provider=model)})
    subprocess.run([node, str(ROOT / "tests/ui_smoke.js")], cwd=ROOT, check=True,
                   input=json.dumps(fixtures, ensure_ascii=False).encode("utf-8"))


if __name__ == "__main__":
    main()
