"""Linux Docker test of the cluster proxy with disposable loopback replicas."""

import socket
import struct
import subprocess
import tempfile
import time
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import httpx


def check():
    requests = []

    class Replica(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_POST(self):
            key = self.headers.get("Idempotency-Key")
            self.rfile.read(int(self.headers["Content-Length"]))
            requests.append((key, self.server.server_port, self.client_address[1]))
            if key == "lost":
                # Abort after receipt and before writing any response headers.
                self.connection.setsockopt(
                    socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0)
                )
                self.close_connection = True
                self.connection.close()
                return
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args):
            pass

    with ExitStack() as stack:
        lab = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        config = Path("tests/cluster/nginx.conf").read_text()
        for port in ("18701", "18702"):
            server = stack.enter_context(ThreadingHTTPServer(("127.0.0.1", 0), Replica))
            Thread(target=server.serve_forever, daemon=True).start()
            stack.callback(server.shutdown)
            config = config.replace(":" + port, ":" + str(server.server_port))
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        (lab / "nginx.conf").write_text(config.replace(":18700 ", f":{port} "))
        subprocess.run(
            [
                "openssl",
                "req",
                "-x509",
                "-nodes",
                "-newkey",
                "rsa:2048",
                "-days",
                "1",
                "-subj",
                "/CN=localhost",
                "-addext",
                "subjectAltName=IP:127.0.0.1",
                "-keyout",
                str(lab / "key.pem"),
                "-out",
                str(lab / "cert.pem"),
            ],
            stderr=subprocess.PIPE,
            check=True,
        )
        container = subprocess.check_output(
            [
                "docker",
                "run",
                "-d",
                "--network",
                "host",
                "-v",
                f"{lab}:/lab:ro",
                "nginx:alpine",
                "nginx",
                "-c",
                "/lab/nginx.conf",
                "-g",
                "daemon off;",
            ],
            text=True,
        ).strip()
        stack.callback(
            subprocess.run, ["docker", "rm", "-f", container], stdout=subprocess.PIPE
        )
        import ssl

        context = ssl.create_default_context(cafile=str(lab / "cert.pem"))
        client = stack.enter_context(
            httpx.Client(
                base_url=f"https://127.0.0.1:{port}", verify=context, trust_env=False
            )
        )

        def post(key):
            return client.post(
                "/api/run",
                json={"prompt": "synthetic"},
                headers={"Idempotency-Key": key},
            ).status_code

        for _ in range(60):
            try:
                assert post("warm") == 200
                break
            except httpx.ConnectError:
                time.sleep(0.1)
        else:
            raise RuntimeError(
                subprocess.check_output(["docker", "logs", container], text=True)
            )
        for _ in range(3):
            assert post("warm") == 200
        initial = {r[1:] for r in requests}
        assert len(initial) == 2, requests
        time.sleep(2.5)
        assert post("fresh") == 200
        assert requests[-1][1:] not in initial, requests
        assert post("lost") == 502
        assert sum(key == "lost" for key, _, _ in requests) == 1, requests
        assert post("after") == 200
        logs = subprocess.check_output(
            ["docker", "logs", container], stderr=subprocess.STDOUT, text=True
        )
        assert (
            "Connection reset by peer" in logs
            and "reading response header from upstream" in logs
        ), logs[-1200:]
        print(
            "Two warm upstream connections, new socket after idle, one failed POST without proxy replay, next POST succeeded."
        )


if __name__ == "__main__":
    check()
