import os
import socket
import subprocess
import sys
import time
from urllib.request import urlopen

import pytest

import arvadio
from arvadio.cli import main


def cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "arvadio.cli", *args],
        check=False,
        capture_output=True,
        text=True,
        env=dict(os.environ, NO_COLOR="1", CI="true"),
        timeout=10,
    )


def test_commands(tmp_path):
    assert (
        "Arvadio  v" in cli().stdout and "Build beyond the prototype." in cli().stdout
    )
    assert arvadio.__version__ in cli("--version").stdout
    assert "docs" in cli("--help").stdout
    assert cli("run", "missing.py").returncode == 2
    bad = tmp_path / "bad.py"
    bad.write_text("if ?")
    assert cli("run", str(bad)).returncode == 2


@pytest.mark.parametrize("interrupt", [True, False])
def test_server(interrupt):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    import signal

    p = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "arvadio.cli",
            "run",
            "examples/minimal.py",
            "--port",
            str(port),
        ],
        start_new_session=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        for _ in range(80):
            assert p.poll() is None
            try:
                with urlopen(f"http://127.0.0.1:{port}/health", timeout=1) as res:
                    assert res.read() == b"ok"
                    return
            except OSError:
                time.sleep(0.1)
        pytest.fail("Server did not start")
    finally:
        if p.poll() is None:
            os.killpg(p.pid, signal.SIGINT if interrupt else signal.SIGTERM)
        output = p.communicate(timeout=15)[0]
        if interrupt:
            assert p.returncode == 0, output
            assert output.index("Stopping Arvadio") < output.index("Arvadio stopped.")
            assert "Traceback" not in output


def test_docs(monkeypatch):
    seen = []
    monkeypatch.setattr("arvadio.cli.open_url", seen.append)
    monkeypatch.setattr(sys, "argv", ["arvadio", "docs"])
    main()
    assert len(seen) == 1


def test_serve(capsys):
    with pytest.raises(TypeError):
        arvadio.serve(object())
    for opts in [
        {"show_tool_details": True},
        {"agent_names": {"a": 2}},
        {"storage": "."},
        {"max_chars": 0},
    ]:
        with pytest.raises(ValueError):
            arvadio.serve(str, **opts)
    assert arvadio.create_app(str).title == "Arvadio"


def test_first_launch(monkeypatch, tmp_path):
    from pathlib import Path

    from arvadio.cli import welcome

    seen = []
    monkeypatch.setattr("arvadio.cli.interactive", lambda: True)
    monkeypatch.setenv("DISPLAY", ":1")
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr("builtins.input", lambda _: seen.append("offer") or "n")
    monkeypatch.setattr("arvadio.cli.open_url", seen.append)
    welcome()
    welcome()
    assert seen == ["offer"]


def test_project_settings(tmp_path):
    from arvadio.cli import settings

    ui = tmp_path / "ui.py"
    path = tmp_path / "arvadio.toml"
    path.write_text("[server]\nnetwork = true\nport = 9191\nopen_browser = false")
    assert settings(ui) == {"network": True, "port": 9191, "open_browser": False}
    path.write_text('[server]\nnetwork = "false"')
    with pytest.raises(ValueError):
        settings(ui)


def test_busy_port():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        port = str(listener.getsockname()[1])
        result = cli("run", "examples/minimal.py", "--port", port)
    assert result.returncode == 2
    assert f"Port {port} is already in use" in result.stderr


def test_browser_launch(monkeypatch, capsys):
    from arvadio.browser import open_url

    url = "http://127.0.0.1:8501"

    def launch(command, **kwargs):
        assert command[-1] == url
        assert kwargs["stderr"] == kwargs["stdout"] == subprocess.DEVNULL
        raise subprocess.TimeoutExpired(command, 8)

    monkeypatch.setattr(subprocess, "run", launch)
    assert not open_url(url)
    assert url in capsys.readouterr().err


def test_friendly_hints():
    import sqlite3

    from arvadio.feedback import service_hint

    class RateLimit(Exception):
        status_code = 429

    hint = service_hint(RateLimit("private data"))
    assert "quota" in hint and "private data" not in hint
    error = sqlite3.OperationalError("private data")
    error.sqlite_errorcode = sqlite3.SQLITE_BUSY
    hint = service_hint(error)
    assert "database edits" in hint and "private data" not in hint


def test_debug_startup_does_not_print_exception_body(tmp_path):
    path = tmp_path / "broken.py"
    path.write_text('raise RuntimeError("private provider body")')
    result = cli("run", str(path), "--debug")
    assert result.returncode == 2
    assert "broken.py line 1" in result.stderr and "RuntimeError" in result.stderr
    assert "private provider body" not in result.stderr


def test_debug_requires_localhost():
    result = cli("run", "examples/minimal.py", "--debug", "--network")
    assert result.returncode == 2 and "127.0.0.1" in result.stderr


def test_missing_model_setting(tmp_path):
    path = tmp_path / "app.py"
    path.write_text('raise KeyError("CHAT_MODEL")')
    result = cli("run", str(path))
    assert result.returncode == 2 and "Set CHAT_MODEL" in result.stderr


@pytest.mark.parametrize("persistent_dns", [True, False])
def test_tunnel_waits_for_registration(monkeypatch, capsys, persistent_dns):
    from arvadio import sharing

    links = sharing.Links()

    class Child:
        def terminate(self):
            pass

        def poll(self):
            return None

        def wait(self, timeout=None):
            pass

        @property
        def stdout(self):
            yield "error from https://api.trycloudflare.com/tunnel"
            yield "| https://sample-123.trycloudflare.com |"
            assert not links.tunnel
            yield "Registered tunnel connection"
            assert links.tunnel == "https://sample-123.trycloudflare.com"

    monkeypatch.setattr(sharing, "client_binary", lambda: "cloudflared")
    monkeypatch.setattr(sharing.subprocess, "Popen", lambda *a, **kw: Child())
    checks = []

    def check(candidate):
        assert links.tunnel is None
        checks.append(candidate)
        return (
            sharing.PendingDNS("DNS pending")
            if persistent_dns or len(checks) == 1
            else None
        )

    monkeypatch.setattr(links, "check_public", check)
    monkeypatch.setattr(links.stopped, "wait", lambda seconds: None)
    links.connect("http://127.0.0.1:8501")
    assert len(checks) == 2
    output = capsys.readouterr().out
    assert links.link("https://sample-123.trycloudflare.com") in output
    assert ("unverified" in output) == persistent_dns
    assert links.tunnel is None


def test_public_probe(monkeypatch):
    from urllib.error import URLError

    from fastapi.testclient import TestClient

    from arvadio import sharing

    links = sharing.Links()
    candidate = "https://sample-123.trycloudflare.com"

    def dns_failure(address, timeout):
        assert links.secret not in address
        raise URLError(socket.gaierror())

    monkeypatch.setattr(sharing.urllib.request, "urlopen", dns_failure)
    assert "DNS" in links.check_public(candidate)

    with TestClient(sharing.LinkAccess(arvadio.create_app(str), links)) as client:

        def probe(address, timeout):
            from io import BytesIO

            reply = client.get("/.well-known/arvadio-ready")
            assert reply.headers["cache-control"] == "no-store"
            assert links.secret not in reply.text
            result = BytesIO(reply.content)
            result.geturl = lambda: address
            return result

        monkeypatch.setattr(sharing.urllib.request, "urlopen", probe)
        assert links.check_public(candidate) is None
        assert sharing.Links().check_public(candidate) is not None


def test_export_offline(tmp_path):
    dest = tmp_path / "Arvadio.md"
    assert cli("docs", "--export", str(dest)).returncode == 0
    guide = dest.read_text()
    assert "arvadio.serve" in guide and "arvadio.invoke_ui" in guide
    assert cli("docs", "--export", str(dest)).returncode != 0
    assert dest.read_text() == guide


def test_grouped_options_before_start(tmp_path):
    script = tmp_path / "bad_options.py"
    script.write_text(
        "import arvadio\narvadio.serve(str,stream='do-not-log',threads=1)\n"
    )
    result = cli("run", str(script), "--no-share", "--no-browser")
    assert result.returncode == 2
    assert "CFG01" in result.stderr
    assert "stream expects True or False, received str" in result.stderr
    assert "threads expects True or False, received int" in result.stderr
    assert "stream=True" in result.stderr and "threads=True" in result.stderr
    assert "do-not-log" not in result.stderr
    assert "Ready" not in result.stdout
