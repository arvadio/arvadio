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
    assert "Arvadio  v" in cli().stdout and "Build beyond the prototype." in cli().stdout
    assert arvadio.__version__ in cli("--version").stdout
    assert "docs" in cli("--help").stdout
    assert cli("run", "missing.py").returncode == 2
    bad = tmp_path / "bad.py"
    bad.write_text("if ?")
    assert cli("run", str(bad)).returncode == 2


def test_server():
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
            os.killpg(p.pid, signal.SIGTERM)
        p.wait(timeout=5)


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


def test_tunnel_waits_for_registration(monkeypatch, capsys):
    from arvadio import sharing

    links = sharing.Links()

    class Child:
        def terminate(self):
            pass

        def wait(self):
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
    links.connect("http://127.0.0.1:8501")
    assert links.link("https://sample-123.trycloudflare.com") in capsys.readouterr().out
    assert links.tunnel is None
