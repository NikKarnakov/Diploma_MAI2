"""Локальное веб-приложение. Python 3.10+; HF-режимы используют обучающую .venv."""
import argparse
import json
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from agents import analyze
from portfolio import validate, resource_tool

ROOT = Path(__file__).resolve().parent
LIMIT = 1_000_000

class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, content_type):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def json(self, code, obj):
        self.send(code, json.dumps(obj, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        routes = {"/": ("static/index.html", "text/html; charset=utf-8"),
                  "/app.js": ("static/app.js", "application/javascript; charset=utf-8"),
                  "/style.css": ("static/style.css", "text/css; charset=utf-8"),
                  "/mai-logo.png": ("static/mai-logo.png", "image/png"),
                  "/api/sample": ("data/portfolio.json", "application/json; charset=utf-8"),
                  "/api/sample-blocked": ("data/portfolio_blocked.json", "application/json; charset=utf-8"),
                  "/api/sample-on-time": ("data/portfolio_on_time.json", "application/json; charset=utf-8"),
                  "/api/sample-v021": ("data/portfolio_v0.2.1.json", "application/json; charset=utf-8"),
                  "/api/sample-original": ("data/portfolio_original.json", "application/json; charset=utf-8")}
        path = urlsplit(self.path).path
        if path == "/favicon.ico":
            return self.send(204, b"", "image/x-icon")
        if path not in routes:
            return self.json(404, {"error": "Не найдено"})
        relative, mime = routes[path]
        self.send(200, (ROOT / relative).read_bytes(), mime)

    def do_POST(self):
        path = urlsplit(self.path).path
        if path not in ("/api/analyze", "/api/preview"):
            return self.json(404, {"error": "Не найдено"})
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return self.json(415, {"error": "Требуется application/json"})
        origin = self.headers.get("Origin")
        if origin and origin not in {f"http://127.0.0.1:{self.server.server_port}",
                                     f"http://localhost:{self.server.server_port}"}:
            return self.json(403, {"error": "Разрешены только локальные запросы"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= LIMIT:
                raise ValueError("Размер данных должен быть от 1 байта до 1 МБ.")
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict) or "portfolio" not in body:
                raise ValueError("Ожидается объект portfolio.")
            if path == "/api/preview":
                # Только проверка исходных данных и расчёт исходной загрузки для интерфейса.
                # Не запускает агентов, LLM и не создаёт итоговый отчёт анализа.
                data = validate(body["portfolio"])
                _, rows = resource_tool(data)
                result = {"loads": rows}
            else:
                result = analyze(body["portfolio"], body.get("mode", "coordinated"), body.get("model", "qwen2.5:3b"), adapter_path=getattr(self.server, "adapter_path", None))
            self.json(200, result)
        except (ValueError, TypeError, KeyError) as e:
            self.json(400, {"error": str(e)})
        except RuntimeError as e:
            self.json(502, {"error": str(e)})

def main():
    parser = argparse.ArgumentParser(description="Локальный прототип поддержки портфеля")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--adapter", type=Path, help="Путь к локальному best_adapter")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.adapter_path = args.adapter
        print(f"Открой http://127.0.0.1:{args.port} в браузере. Ctrl+C для остановки.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nСервер остановлен.")

if __name__ == "__main__":
    main()
