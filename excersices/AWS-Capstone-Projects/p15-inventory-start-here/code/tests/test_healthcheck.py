"""The container health check script (scripts/healthcheck.py): stdlib only, exit 0 when healthy, 1 otherwise.
The script is loaded by path because scripts/ is not a package. Offline: the server runs on 127.0.0.1 in a thread."""

import importlib.util
import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "healthcheck.py"


@pytest.fixture(scope="module")
def hc():
    spec = importlib.util.spec_from_file_location("healthcheck", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def serve(status: int, body: bytes):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 (http.server naming)
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):  # keep test output quiet
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}/health"


def closed_port_url() -> str:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]  # bound then released: nothing listens here
    return f"http://127.0.0.1:{port}/health"


def test_pure_check_accepts_only_200_with_status_ok(hc):
    assert hc.is_healthy(200, b'{"status": "ok"}') is True
    assert hc.is_healthy(500, b'{"status": "ok"}') is False  # right body, wrong status
    assert hc.is_healthy(200, b'{"status": "degraded"}') is False
    assert hc.is_healthy(200, b"not json") is False
    assert hc.is_healthy(200, b"[1, 2]") is False  # JSON, but not an object


def test_exit_0_when_the_service_answers_ok(hc):
    server, url = serve(200, b'{"status": "ok"}')
    try:
        assert hc.main(["healthcheck.py", url]) == 0
    finally:
        server.shutdown()


def test_exit_1_when_the_service_answers_500(hc):
    server, url = serve(500, b'{"status": "ok"}')
    try:
        assert hc.main(["healthcheck.py", url]) == 1
    finally:
        server.shutdown()


def test_exit_1_when_nothing_listens(hc):
    assert hc.main(["healthcheck.py", closed_port_url()]) == 1


def test_url_comes_from_the_environment_when_no_argument(hc, monkeypatch):
    server, url = serve(200, b'{"status": "ok"}')
    monkeypatch.setenv("HEALTH_URL", url)
    try:
        assert hc.main(["healthcheck.py"]) == 0
    finally:
        server.shutdown()
