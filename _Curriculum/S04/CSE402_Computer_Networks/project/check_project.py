"""Run one candidate against a controlled set of loopback HTTPS observations."""
import importlib.util
import socket
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "labs" / "lab4"))
from observe_service import local_endpoint


class ReleaseHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        bodies = {
            "/current": (200, "application/json", b'{"release":"v7","state":"ready","items":0}'),
            "/stale": (200, "application/json", b'{"release":"v6","state":"ready"}'),
            "/starting": (200, "application/json", b'{"release":"v7","state":"starting"}'),
            "/invalid": (200, "application/json", b"{"),
            "/nonfinite": (200, "application/json", b'{"release":"v7","state":"ready","items":NaN}'),
            "/array": (200, "application/json", b"[]"),
            "/type": (200, "text/plain", b'{"release":"v7","state":"ready"}'),
            "/partial": (200, "application/json", b'{"release":"v7"'),
            "/offline": (503, "text/plain", b"maintenance"),
        }
        status, media, body = bodies.get(self.path, (404, "text/plain", b"missing"))
        self.send_response(status)
        self.send_header("Content-Type", media + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body) + (12 if self.path == "/partial" else 0)))
        self.end_headers()
        self.wfile.write(body)
        self.close_connection = True

    def log_message(self, format_string, *arguments):
        pass


def main():
    spec = importlib.util.spec_from_file_location("candidate", Path(sys.argv[1]))
    candidate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(candidate)
    failed = 0
    with local_endpoint(ReleaseHandler) as (port, context):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as reserved:
            reserved.bind(("127.0.0.1", 0))
            cases = [
                ("localhost", port, "/current", "v7", ("ready", 200)),
                ("localhost", port, "/current", "v8", ("contract", 200)),
                ("localhost", port, "/stale", "v7", ("contract", 200)),
                ("localhost", port, "/starting", "v7", ("contract", 200)),
                ("localhost", port, "/array", "v7", ("contract", 200)),
                ("localhost", port, "/invalid", "v7", ("contract", 200)),
                ("localhost", port, "/nonfinite", "v7", ("contract", 200)),
                ("localhost", port, "/type", "v7", ("contract", 200)),
                ("localhost", port, "/partial", "v7", ("incomplete", 200)),
                ("localhost", port, "/offline", "v7", ("http", 503)),
                ("localhost", port, "/missing", "v7", ("http", 404)),
                ("127.0.0.1", port, "/current", "v7", ("identity", None)),
                ("127.0.0.1", reserved.getsockname()[1], "/current", "v7", ("refused", None)),
            ]
            for host, target_port, path, release, expected in cases:
                try:
                    actual = candidate.inspect_release(host, target_port, path, release, context)
                except Exception as error:
                    actual = type(error).__name__
                ok = actual == expected
                failed += int(not ok)
                print(f"[{'PASS' if ok else 'FAIL'}] {host}{path} target={release} expected={expected} got={actual}")
    print(f"{len(cases) - failed}/{len(cases)} cases passed")
    return int(failed != 0)


if __name__ == "__main__":
    sys.exit(main())
