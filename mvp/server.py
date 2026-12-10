"""Run: python -m mvp.server --host 127.0.0.1 --port 8080."""
import argparse
import json
import os
import re
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from .calculation import calculate, ValidationError, METHOD
from .export import xlsx
from .storage import Store

STATIC = Path(__file__).parent / "static"


class Handler(BaseHTTPRequestHandler):
    def __init__(self, *args, store, **kwargs):
        self.store = store
        super().__init__(*args, **kwargs)

    def send(self, code, body, content_type="application/json; charset=utf-8", extra=None):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self'; img-src 'self' data:; script-src 'self'; frame-ancestors 'none'")
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/health":
            return self.send(200, {"status": "ok", "method": METHOD, "schema": 1})
        if path == "/api/calculations":
            return self.send(200, self.store.list())
        match = re.fullmatch(r"/api/calculations/([a-f0-9]{32})(/export.xlsx)?", path)
        if match:
            record = self.store.get(match[1])
            if not record:
                return self.send(404, {"error": "Запись не найдена."})
            if match[2]:
                return self.send(200, xlsx(record), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", {"Content-Disposition": f'attachment; filename="EmissionProbe_{match[1][:8]}.xlsx"'})
            return self.send(200, record)
        assets = {"/": ("index.html", "text/html; charset=utf-8"),
                  "/style.css": ("style.css", "text/css; charset=utf-8"),
                  "/app.js": ("app.js", "text/javascript; charset=utf-8")}
        if path in assets:
            name, mime = assets[path]
            return self.send(200, (STATIC / name).read_bytes(), mime)
        return self.send(404, {"error": "Страница не найдена."})

    def mutation_allowed(self):
        # A local, single-user service; reject cross-origin browser mutations.
        origin = self.headers.get("Origin")
        if origin and urlparse(origin).netloc != self.headers.get("Host"):
            self.send(403, {"error": "Запрос другого источника отклонён."})
            return False
        return True

    def do_POST(self):
        if not self.mutation_allowed():
            return
        path = urlparse(self.path).path
        if path not in ("/api/preview", "/api/calculations"):
            return self.send(404, {"error": "Маршрут не найден."})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 32768:
                return self.send(413, {"error": "Размер JSON должен быть от 1 до 32768 байт."})
            if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                return self.send(415, {"error": "Используйте application/json."})
            result = calculate(json.loads(self.rfile.read(size)))
            return self.send(200 if path == "/api/preview" else 201,
                             result if path == "/api/preview" else self.store.save(result))
        except ValidationError as e:
            return self.send(422, {"error": str(e), "field": e.field})
        except (ValueError, UnicodeDecodeError, RecursionError):
            return self.send(400, {"error": "Некорректный JSON."})

    def do_DELETE(self):
        if not self.mutation_allowed():
            return
        match = re.fullmatch(r"/api/calculations/([a-f0-9]{32})", urlparse(self.path).path)
        if match and self.store.delete(match[1]):
            return self.send(200, {"deleted": True})
        self.send(404, {"error": "Запись не найдена."})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    store = Store(os.environ.get("EMISSIONPROBE_DB", "data/emissionprobe.sqlite3"))
    server = ThreadingHTTPServer((args.host, args.port), partial(Handler, store=store))
    print(f"EmissionProbe http://{args.host}:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
