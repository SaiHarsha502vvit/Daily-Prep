"""Observe name, TCP, TLS and HTTP outcomes using a loopback service."""

from contextlib import contextmanager
from http.client import HTTPSConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import socket
import ssl
import subprocess
import tempfile
from threading import Thread


class StatusHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        status, body = (200, b"ready") if self.path == "/ready" else (404, b"missing")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format_string, *arguments):
        pass


@contextmanager
def local_endpoint(handler=StatusHandler):
    with tempfile.TemporaryDirectory(prefix="b4-net-tls-") as folder:
        root = Path(folder).resolve(strict=True)
        if root.parent != Path(tempfile.gettempdir()).resolve(strict=True) or not root.name.startswith("b4-net-tls-"):
            raise RuntimeError("could not validate scratch directory")
        key = root / "loopback.key"
        cert = root / "loopback.pem"
        subprocess.run([
            "openssl", "req", "-new", "-x509", "-newkey", "rsa:2048",
            "-nodes", "-days", "1", "-keyout", key, "-out", cert, "-subj", "/CN=localhost",
            "-addext", "subjectAltName=DNS:localhost",
        ], capture_output=True, check=True, timeout=30)

        server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server_context.minimum_version = ssl.TLSVersion.TLSv1_3
        server_context.load_cert_chain(cert, key)
        client_context = ssl.create_default_context(cafile=str(cert))
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            server.socket = server_context.wrap_socket(server.socket, server_side=True)
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                yield server.server_port, client_context
            finally:
                server.shutdown()
                thread.join(timeout=3)


def request(port, path, context):
    connection = HTTPSConnection("localhost", port, timeout=2, context=context)
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        return response.status, response.read()
    finally:
        connection.close()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    names = socket.getaddrinfo("localhost", None, socket.AF_INET, socket.SOCK_STREAM)
    require("127.0.0.1" in {item[4][0] for item in names}, "localhost did not resolve to IPv4 loopback")
    print("Name: localhost resolves to IPv4 loopback")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as reserved:
        reserved.bind(("127.0.0.1", 0))
        try:
            with socket.create_connection(reserved.getsockname(), timeout=5):
                raise RuntimeError("unexpected connection without a listener")
        except ConnectionRefusedError:
            print("TCP: refused connection to a bound but unlistened port")

    with local_endpoint() as (port, context):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=2) as raw:
                with context.wrap_socket(raw, server_hostname="other.test"):
                    raise RuntimeError("unexpected identity match")
        except ssl.SSLCertVerificationError:
            print("TLS: TCP connected but the presented certificate did not match other.test")

        with socket.create_connection(("127.0.0.1", port), timeout=2) as raw:
            with context.wrap_socket(raw, server_hostname="localhost") as secure:
                version = secure.version()
                require(version == "TLSv1.3", "unexpected protocol version")
                print(f"TLS: certificate verified for localhost using {version}")

        for path, expected in [("/missing", (404, b"missing")), ("/ready", (200, b"ready"))]:
            result = request(port, path, context)
            require(result == expected, f"expected {expected!r}, received {result!r}")
            print(f"HTTP: {path} -> {result[0]} {result[1].decode('ascii')}")
    print("RESULT: ALL PASS")


if __name__ == "__main__":
    main()
