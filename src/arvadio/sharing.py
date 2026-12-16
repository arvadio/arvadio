"""Temporary development links for the bundled client."""

import hashlib
import os
import platform
import re
import secrets
import shutil
import subprocess
import tarfile
import tempfile
import threading
import urllib.request
from pathlib import Path

from starlette.requests import Request
from starlette.responses import JSONResponse

VERSION = "2026.12.0"
HASHES = {
    "cloudflared-darwin-amd64.tgz": "09d1bf18ac1659e14d008e4111be2e312b0227173ace39f96219c8e1fa3bf5a7",
    "cloudflared-darwin-arm64.tgz": "898c3fbb9660b56c1badc03e9cb978e9c503c206dc9ce611126da681de726d60",
    "cloudflared-linux-amd64": "55a73f40dfac9bee4a3bde83d8e8ff9364ba35816c4921adca949dc4fb9ba3ef",
    "cloudflared-linux-arm64": "113022beb797eb4bb1fa4a32f451aac7ea013dbfad1a55ee22b59c424bf2d373",
    "cloudflared-windows-amd64.exe": "d0e5ea55d46d0d28e5b55029f5a960b08751594634eb75e43652aeeb0082bcba",
}


def client_binary():
    installed = shutil.which("cloudflared")
    if installed:
        return installed
    system = platform.system().lower()
    machine = platform.machine().lower()
    arch = {"x86_64": "amd64", "aarch64": "arm64"}.get(machine, machine)
    name = f"cloudflared-{system}-{arch}" + {"windows": ".exe", "darwin": ".tgz"}.get(
        system, ""
    )
    if name not in HASHES:
        raise OSError("unsupported system")
    folder = Path.home() / ".arvadio" / "bin" / VERSION
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    target = folder / ("cloudflared.exe" if system == "windows" else "cloudflared")
    if target.is_file():
        return str(target)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        download = Path(tmp) / name
        url = f"https://github.com/cloudflare/cloudflared/releases/download/{VERSION}/{name}"
        with (
            urllib.request.urlopen(url, timeout=25) as source,
            download.open("wb") as out,
        ):
            shutil.copyfileobj(source, out)
        if hashlib.sha256(download.read_bytes()).hexdigest() != HASHES[name]:
            raise OSError("download integrity check failed")
        if name.endswith(".tgz"):
            with tarfile.open(download) as tar:
                member = next(
                    m for m in tar if m.isfile() and Path(m.name).name == "cloudflared"
                )
                download = Path(tmp) / "cloudflared"
                with tar.extractfile(member) as src, download.open("wb") as out:
                    shutil.copyfileobj(src, out)
        download.chmod(0o700)
        os.replace(download, target)
    return str(target)


class Links:
    def __init__(self):
        self.secret = secrets.token_urlsafe(24)
        self.tunnel = None
        self.lock = threading.Lock()
        self.process = None
        self.closed = False

    def link(self, url):
        return url + "/#share=" + self.secret

    def close(self):
        with self.lock:
            self.closed = True
            child = self.process
        if child and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()

    def connect(self, url):
        try:
            binary = client_binary()
            with self.lock:
                if self.closed:
                    return
                self.process = child = subprocess.Popen(
                    [binary, "tunnel", "--no-autoupdate", "--url", url],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    errors="replace",
                )
            timer = threading.Timer(45, child.terminate)
            timer.daemon = True
            timer.start()
            candidate = None
            try:
                for line in child.stdout:
                    match = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com\b", line)
                    if match and match[0] != "https://api.trycloudflare.com":
                        candidate = match[0]
                    if (
                        "Registered tunnel connection" in line
                        and candidate
                        and not self.tunnel
                    ):
                        timer.cancel()
                        self.tunnel = candidate
                        print("   Cloudflare   " + self.link(candidate), flush=True)
            finally:
                timer.cancel()
                child.wait()
        except (OSError, tarfile.TarError, StopIteration, subprocess.SubprocessError):
            pass
        finally:
            self.tunnel = None
            if not self.closed:
                print(
                    "   Cloudflare   Unavailable. Check connectivity and cloudflared installation. Local chat is still running.",
                    flush=True,
                )


class LinkAccess:
    def __init__(self, app, links):
        self.app, self.links = app, links

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            req = Request(scope)
            tunnel = self.links.tunnel
            if tunnel and req.headers.get("host") == tunnel[8:]:
                scope = dict(scope, scheme="https")
            local = (
                req.client
                and req.client.host in ("127.0.0.1", "::1")
                and req.url.hostname in ("localhost", "127.0.0.1", "::1")
            )
            if (
                not local
                and scope["path"].startswith("/api/")
                and (
                    self.links.closed
                    or not secrets.compare_digest(
                        req.headers.get("x-arvadio-share", "").encode(),
                        self.links.secret.encode(),
                    )
                )
            ):
                return await JSONResponse(
                    {
                        "detail": "Open the complete share link from the running Arvadio terminal, including #share=…."
                    },
                    403,
                )(scope, receive, send)
        await self.app(scope, receive, send)
