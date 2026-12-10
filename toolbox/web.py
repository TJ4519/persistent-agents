"""Loopback HTTP adapter for the persistent desk."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import secrets
from urllib.parse import unquote, urlsplit

from .state import StoreError


class RequestError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def serve(store, port):
    page = Path(__file__).with_name("review.html").read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def reply(self, status, kind, content, policy=None):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            if policy:
                self.send_header("Content-Security-Policy", policy)
            self.end_headers()
            self.wfile.write(content)

        def send_json(self, status, content):
            self.reply(status, "application/json; charset=utf-8", json.dumps(content).encode())

        def show_page(self):
            nonce = secrets.token_urlsafe(24)
            policy = (
                f"default-src 'none'; script-src 'nonce-{nonce}'; style-src 'nonce-{nonce}'; "
                "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
            )
            self.reply(200, "text/html; charset=utf-8", page.replace(b"{{nonce}}", nonce.encode()), policy)

        def check_origin(self):
            expected_port = self.server.server_port
            host = self.headers.get("Host", "")
            hosts = {f"127.0.0.1:{expected_port}", f"localhost:{expected_port}"}
            if expected_port == 80:
                hosts.update(("127.0.0.1", "localhost"))
            if host not in hosts:
                raise RequestError(403, "Use the loopback address printed by the server.")
            origin = self.headers.get("Origin")
            if origin and origin != f"http://{host}":
                raise RequestError(403, "The request originated outside the desk.")

        def payload(self, required=(), optional=()):
            if self.headers.get_content_type() != "application/json":
                raise RequestError(415, "Send a JSON object.")
            try:
                length = int(self.headers["Content-Length"] or "0")
            except ValueError as error:
                raise RequestError(400, "Invalid content length.") from error
            if not 0 < length <= 32_768:
                raise RequestError(400, "Supply a JSON object of at most 32 KB.")
            try:
                data = json.loads(self.rfile.read(length))
            except (UnicodeError, ValueError) as error:
                raise RequestError(400, "Invalid JSON.") from error
            if not isinstance(data, dict) or not set(required).issubset(data):
                raise RequestError(400, "Missing required fields.")
            if data.keys() - set((*required, *optional)):
                raise RequestError(400, "Unexpected fields.")
            if any(not isinstance(value, str) for value in data.values()):
                raise RequestError(400, "Field values must be strings.")
            return data

        def route(self, path):
            if self.command == "GET" and path == "/":
                self.show_page()
                return

            scheme, _, token = self.headers.get("Authorization", "").partition(" ")
            if scheme.lower() != "bearer" or not token.strip():
                raise RequestError(401, "Enter your desk token.")
            actor = store.identity(token.strip())
            parts = [unquote(part) for part in path.strip("/").split("/")]
            if self.command == "GET":
                if parts == ["api", "work"]:
                    result = store.list_work(actor)
                elif len(parts) == 3 and parts[:2] == ["api", "work"]:
                    result = store.inspect(actor, parts[2])
                elif parts == ["api", "lessons"]:
                    result = store.lessons(actor)
                elif parts == ["api", "health"]:
                    result = {**store.health(actor), "actor": actor}
                else:
                    raise RequestError(404, "Page not found.")
            elif parts == ["api", "work"]:
                data = self.payload(("event", "account"))
                result = store.submit(actor, data["event"], data["account"], "browser")
            elif len(parts) == 4 and parts[:2] == ["api", "work"] and parts[3] == "review":
                data = self.payload(("proposal", "decision"), ("edited", "lesson"))
                if data["decision"] not in ("approve", "reject", "edit"):
                    raise RequestError(400, "Choose approve, reject, or edit.")
                result = store.review(
                    actor, parts[2], data["proposal"], data["decision"],
                    data.get("edited", ""), data.get("lesson", ""), "browser",
                )
            elif len(parts) == 4 and parts[:2] == ["api", "lessons"] and parts[3] == "revoke":
                self.payload()
                if not parts[2].isascii() or not parts[2].isdecimal() or len(parts[2]) > 18:
                    raise RequestError(404, "Lesson not found.")
                result = store.revoke(actor, int(parts[2]), "browser")
            else:
                raise RequestError(404, "Page not found.")
            self.send_json(200, result)

        def handle_request(self):
            try:
                self.check_origin()
                try:
                    parsed = urlsplit(self.path)
                except ValueError as error:
                    raise RequestError(400, "Invalid request path.") from error
                if parsed.scheme or parsed.netloc:
                    raise RequestError(400, "Use a local request path.")
                self.route(parsed.path)
            except (RequestError, StoreError) as error:
                self.send_json(error.status, {"error": str(error)})

        do_GET = handle_request
        do_POST = handle_request

    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        url = f"http://127.0.0.1:{server.server_port}"
        print(json.dumps({"url": url}), flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
