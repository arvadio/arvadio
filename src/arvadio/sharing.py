"""Temporary development links for the bundled client."""

import hashlib
import os
import platform
import re
import secrets
import shutil
import socket
import subprocess
import tarfile
import tempfile
import threading
import time
import urllib.request
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError, URLError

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


class PendingDNS(str):
    """The launching computer could not resolve the assigned hostname."""


class Links:
    def __init__(self):
        self.stopped = threading.Event()
        self.probe = secrets.token_hex(16)
        self.secret = secrets.token_urlsafe(24)
        self.tunnel = None
        self.published = False
        self.lock = threading.Lock()
        self.process = None
        self.closed = False

    def link(self, url):
        return url + "/#share=" + self.secret

    def close(self):
        with self.lock:
            if self.closed:
                return
            self.closed = True
            self.stopped.set()
            child = self.process
        if child and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()

    def check_public(self, candidate):
        # No invitation, cookies or conversation data are sent to the probe.
        address = candidate + "/.well-known/arvadio-ready"
        try:
            with urllib.request.urlopen(address, timeout=4) as response:
                if (
                    response.geturl() == address
                    and response.read(33) == self.probe.encode()
                ):
                    return None
                return "The public address did not reach this Arvadio server."
        except HTTPError as exc:
            exc.close()
            return f"Cloudflare returned HTTP {exc.code}."
        except URLError as exc:
            if isinstance(exc.reason, socket.gaierror):
                return PendingDNS(
                    "DNS could not resolve the temporary trycloudflare.com address."
                )
            return "Could not connect to the public address over HTTPS."
        except (OSError, HTTPException):
            return "The public address did not respond."

    def connect(self, url):
        for attempt in range(2):
            if self.closed:
                return
            self._connect(url, retry=attempt == 0)
            if self.closed or self.published or attempt:
                return
            if self.stopped.wait(3):
                return

    def _connect(self, url, *, retry):
        reason = "Could not start cloudflared. Check installation and internet access."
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
            reason = "Tunnel registration failed. Check outbound connectivity and cloudflared configuration."
            timer = threading.Timer(110, child.terminate)
            timer.daemon = True
            timer.start()
            candidate = None
            registered = False
            try:
                for line in child.stdout:
                    if not self.published:
                        message = line.lower()
                        if "connection refused" in message:
                            reason = "The network refused the connection to Cloudflare."
                        elif (
                            "no such host" in message
                            or "temporary failure in name resolution" in message
                        ):
                            reason = (
                                "DNS could not resolve Cloudflare's tunnel service."
                            )
                        elif "failed to request quick tunnel" in message:
                            reason = "Cloudflare did not issue a Quick Tunnel. Check internet access and try again later."
                        elif "timeout" in message:
                            reason = "The connection to Cloudflare timed out."
                    match = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com\b", line)
                    if match and match[0] != "https://api.trycloudflare.com":
                        candidate = match[0]
                    registered |= "Registered tunnel connection" in line
                    if registered and candidate and not self.tunnel:
                        print(
                            "   Cloudflare   Checking DNS and public access…",
                            flush=True,
                        )
                        deadline = time.monotonic() + 60
                        dns_failures = 0
                        while not self.stopped.is_set() and child.poll() is None:
                            failure = self.check_public(candidate)
                            if isinstance(failure, PendingDNS):
                                dns_failures += 1
                            else:
                                dns_failures = 0
                            if not failure or dns_failures >= 2:
                                with self.lock:
                                    if self.closed or child.poll() is not None:
                                        return
                                    timer.cancel()
                                    self.published = True
                                    self.tunnel = candidate
                                    if failure:
                                        print(
                                            "   Cloudflare   Registered but unverified. Local DNS failed. Try the link on another network, or use the LAN link.",
                                            flush=True,
                                        )
                                    print(
                                        "   Cloudflare   " + self.link(candidate),
                                        flush=True,
                                    )
                                reason = "The tunnel disconnected. The previous link has expired."
                                break
                            reason = failure
                            if time.monotonic() >= deadline:
                                child.terminate()
                                return
                            self.stopped.wait(2)
            finally:
                timer.cancel()
                try:
                    child.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
        except (OSError, tarfile.TarError, StopIteration, subprocess.SubprocessError):
            pass
        finally:
            self.tunnel = None
            if not self.closed and retry and not self.published:
                print(
                    f"   Cloudflare   {reason} Retrying once in 3 seconds…", flush=True
                )
            elif not self.closed:
                print(
                    f"   Cloudflare   {reason} Local and LAN access remain available. "
                    "Restart with --share to retry. https://arvadio.github.io/cli/#cloudflare",
                    flush=True,
                )


class LinkAccess:
    def __init__(self, app, links):
        self.app, self.links = app, links

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            if scope["path"] == "/.well-known/arvadio-ready":
                from starlette.responses import PlainTextResponse

                return await PlainTextResponse(
                    self.links.probe, headers={"Cache-Control": "no-store"}
                )(scope, receive, send)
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
