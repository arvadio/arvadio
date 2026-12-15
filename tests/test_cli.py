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
    assert "C L A R I S" in cli().stdout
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
    monkeypatch.setattr("webbrowser.open", seen.append)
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
    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr("builtins.input", lambda _: seen.append("offer") or "n")
    monkeypatch.setattr("webbrowser.open", seen.append)
    welcome()
    welcome()
    assert seen == ["offer"]
