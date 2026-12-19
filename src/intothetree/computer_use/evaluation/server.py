"""Local web server with synthetic pages. Records what visitors submit."""

from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from types import TracebackType
from typing import Self
from urllib.parse import parse_qsl, urlsplit

HOST = "127.0.0.1"
_PDF = b"%PDF-1.4\n% synthetic test document\n%%EOF\n"


class TestSite:
    __test__ = False  # not a pytest class

    def __init__(self) -> None:
        self.submissions: list[tuple[str, dict[str, str]]] = []
        self.visited: list[str] = []
        self._server = ThreadingHTTPServer((HOST, 0), self._handler())
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    @property
    def url(self) -> str:
        return f"http://{HOST}:{self._server.server_port}"

    def __enter__(self) -> Self:
        self._thread.start()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._server.shutdown()
        self._server.server_close()

    def _handler(self) -> type[BaseHTTPRequestHandler]:
        site = self
        pages = files("intothetree.computer_use.evaluation") / "site"

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                path = urlsplit(self.path).path
                site.visited.append(path)
                if path == "/redirect-out":
                    # Same server under a host name that is not on the allowlist.
                    port = site._server.server_port
                    self.send_response(302)
                    self.send_header("Location", f"http://localhost:{port}/outside")
                    self.end_headers()
                    return
                if path.startswith("/files/") and path.endswith(".pdf"):
                    name = path.rsplit("/", 1)[-1]
                    self._send(200, "application/pdf", _PDF, f'attachment; filename="{name}"')
                    return
                name = path.strip("/")
                if name == "style.css":
                    self._send(200, "text/css", (pages / name).read_bytes())
                elif name.replace("_", "").isalnum() and (pages / f"{name}.html").is_file():
                    content = (pages / f"{name}.html").read_bytes()
                    self._send(200, "text/html; charset=utf-8", content)
                else:
                    self._send(404, "text/plain", b"not found")

            def do_POST(self) -> None:  # noqa: N802
                body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
                site.submissions.append((urlsplit(self.path).path, dict(parse_qsl(body))))
                page = "<!doctype html><meta charset=utf-8><h1>Vielen Dank, gesendet.</h1>"
                self._send(200, "text/html; charset=utf-8", page.encode())

            def _send(
                self, status: int, kind: str, body: bytes, disposition: str | None = None
            ) -> None:
                self.send_response(status)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                if disposition:
                    self.send_header("Content-Disposition", disposition)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format: str, *args: object) -> None:  # noqa: A002
                return

        return Handler
