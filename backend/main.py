"""Serve the local chatbot and its JSON API."""

import argparse
import json
import logging
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from backend.model import ModelUnavailable
from backend.rag import MODES, RetrievalUnavailable, chat

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/mountain-landscape.png": ("mountain-landscape.png", "image/png"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}
MAX_BODY = 16_384
MAX_QUERY = 2_000
LOGGER = logging.getLogger(__name__)


class Handler(BaseHTTPRequestHandler):
    def send_body(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status: int, payload: dict) -> None:
        self.send_body(status, json.dumps(payload).encode(), "application/json; charset=utf-8")

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/api/health":
            self.send_json(HTTPStatus.OK, {"status": "ok"})
        elif path in ASSETS:
            filename, content_type = ASSETS[path]
            self.send_body(HTTPStatus.OK, (FRONTEND / filename).read_bytes(), content_type)
        else:
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def do_POST(self) -> None:
        if self.path != "/api/chat":
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "Use application/json"})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= MAX_BODY:
                raise ValueError("Invalid body size")
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict):
                raise ValueError("Expected an object")
            query = payload.get("query")
            if not isinstance(query, str) or not 1 <= len(query.strip()) <= MAX_QUERY:
                raise ValueError("Invalid query")
            query = query.strip()
            query.encode("utf-8")
        except (ValueError, RecursionError):
            self.send_json(HTTPStatus.BAD_REQUEST, {
                "error": "Send a JSON object with a query of 1–2000 characters (body limit 16 KiB)."
            })
            return

        mode = payload.get("mode")
        if mode not in MODES:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Mode must be pre or rag."})
            return
        try:
            reply = chat(query, mode)
        except RetrievalUnavailable as error:
            LOGGER.exception("Chat retrieval failed")
            self.send_json(HTTPStatus.SERVICE_UNAVAILABLE, {"error": str(error)})
            return
        except ModelUnavailable as error:
            LOGGER.warning("Chat generation failed: %s", error)
            self.send_json(HTTPStatus.SERVICE_UNAVAILABLE, {"error": str(error), "component": "model"})
            return
        except Exception:
            LOGGER.exception("Chat request failed")
            self.send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {
                "error": "The chat request failed. Check the server log for details."
            })
            return
        self.send_json(HTTPStatus.OK, reply)

    def setup(self) -> None:
        super().setup()
        self.connection.settimeout(10)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"RAG demo running at http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
