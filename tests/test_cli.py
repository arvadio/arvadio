import os
import socket
import subprocess
import sys
import time
from urllib.request import urlopen

import pytest

import claris
from claris.cli import main


def cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "claris.cli", *args],
        check=False,
        capture_output=True,
        text=True,
        env=dict(os.environ, NO_COLOR="1", CI="true"),
        timeout=10,
    )


def test_commands(tmp_path):
    assert (
        "Claris  v" in cli().stdout
        and "The application framework for AI workflows." in cli().stdout
    )
    assert claris.__version__ in cli("--version").stdout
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
            "claris.cli",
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
                with urlopen(
                    f"http://127.0.0.1:{port}/_stcore/health", timeout=1
                ) as res:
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
    monkeypatch.setattr("claris.cli.open_url", seen.append)
    monkeypatch.setattr(sys, "argv", ["claris", "docs"])
    main()
    assert len(seen) == 1


def test_serve(capsys):
    with pytest.raises(TypeError):
        claris.serve(object())
    for opts in [
        {"show_tool_details": True},
        {"agent_names": {"a": 2}},
        {"storage": "."},
        {"max_chars": 0},
    ]:
        with pytest.raises(ValueError):
            claris.serve(str, **opts)
    claris.serve(str)
    assert "claris run" in capsys.readouterr().out


def test_first_launch(monkeypatch, tmp_path):
    from pathlib import Path

    from claris.cli import welcome

    seen = []
    monkeypatch.setattr("claris.cli.interactive", lambda: True)
    monkeypatch.setenv("DISPLAY", ":1")
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr("builtins.input", lambda _: seen.append("offer") or "n")
    monkeypatch.setattr("claris.cli.open_url", seen.append)
    welcome()
    welcome()
    assert seen == ["offer"]


def test_private_import():
    assert (
        cli("run", "examples/minimal.py", "--import-sqlite", "--network").returncode
        == 2
    )


def test_desktop_launch_opens_after_health(monkeypatch, capsys):
    from types import SimpleNamespace

    from claris import cli as launcher

    events = []

    class Response:
        def read(self):
            events.append("ready")
            return b"ok"

    class Connection:
        def __init__(self, *args, **kwargs):
            pass

        def request(self, *args):
            pass

        def getresponse(self):
            return Response()

        def close(self):
            pass

    class Child:
        def __init__(self, command, env):
            assert "--logger.hideWelcomeMessage=true" in command
            assert env["STREAMLIT_THEME_BASE"] == "dark"
            self.returncode = None

        def poll(self):
            return self.returncode

        def wait(self):
            self.returncode = 0
            return 0

    monkeypatch.setattr(launcher, "desktop", lambda: True)
    monkeypatch.setattr(launcher, "lan_ip", lambda: "192.168.1.23")
    monkeypatch.setattr(launcher, "HTTPConnection", Connection)
    monkeypatch.setattr(launcher.subprocess, "Popen", Child)
    monkeypatch.setattr(launcher, "open_url", events.append)
    opts = SimpleNamespace(
        host="0.0.0.0", port=8501, no_browser=False, import_sqlite=False
    )
    assert launcher.launch("ui.py", opts, []) == 0
    assert events == ["ready", "http://127.0.0.1:8501"]
    output = capsys.readouterr().out
    assert "http://192.168.1.23:8501" in output and "Streamlit" not in output


def test_project_settings(tmp_path):
    from claris.cli import settings

    ui = tmp_path / "ui.py"
    path = tmp_path / "claris.toml"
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
    assert result.returncode == 1
    assert f"Port {port} is already in use" in result.stderr


def test_browser_launch(monkeypatch, capsys):
    from claris.browser import open_url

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

    from claris.feedback import service_hint

    class RateLimit(Exception):
        status_code = 429

    hint = service_hint(RateLimit("private data"))
    assert "quota" in hint and "private data" not in hint
    error = sqlite3.OperationalError("private data")
    error.sqlite_errorcode = sqlite3.SQLITE_BUSY
    hint = service_hint(error)
    assert "database edits" in hint and "private data" not in hint
