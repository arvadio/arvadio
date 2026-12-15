import argparse
import os
import socket
import subprocess
import sys
import time
import tomllib
from http.client import HTTPConnection, HTTPException
from pathlib import Path

from . import __version__, terminal
from .browser import open_url

DOCS = "https://adityassarode.github.io/claris/"


def interactive():
    return sys.stdout.isatty() and sys.stdin.isatty() and not os.getenv("CI")


def desktop():
    return not os.getenv("CI") and (
        sys.platform in ("darwin", "win32")
        or bool(os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY"))
    )


def welcome(*, offer=True):
    terminal.banner(animate=interactive())
    if offer and interactive() and desktop():
        marker = Path.home() / ".claris" / "welcomed"
        try:
            marker.parent.mkdir(exist_ok=True)
            marker.touch(exist_ok=False)
        except OSError:
            return
        try:
            if input("Open the documentation? [y/N] ").lower() == "y":
                open_url(DOCS)
        except EOFError:
            return


def lan_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("192.0.2.1", 80))
            return sock.getsockname()[0]
    except OSError:
        return None


def launch(path, args, extra):
    host = args.host
    local = "127.0.0.1" if host == "0.0.0.0" else host
    port = args.port
    env = dict(
        os.environ,
        STREAMLIT_CLIENT_TOOLBAR_MODE="minimal",
        STREAMLIT_BROWSER_GATHER_USAGE_STATS="false",
        STREAMLIT_CLIENT_SHOW_ERROR_DETAILS="none",
        STREAMLIT_SERVER_HEADLESS="true",
        STREAMLIT_THEME_BASE="dark",
        STREAMLIT_THEME_BACKGROUND_COLOR="#212121",
        STREAMLIT_THEME_SECONDARY_BACKGROUND_COLOR="#303030",
        STREAMLIT_THEME_SIDEBAR_BACKGROUND_COLOR="#171717",
        STREAMLIT_THEME_TEXT_COLOR="#f4f4f4",
        STREAMLIT_THEME_PRIMARY_COLOR="#b2c7ff",
        STREAMLIT_LOGGER_LEVEL="warning",
        CLARIS_PRIVATE="1" if host == "127.0.0.1" else "0",
        CLARIS_IMPORT_SQLITE="1" if args.import_sqlite else "0",
    )
    command = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(path),
        "--logger.hideWelcomeMessage=true",
        "--server.port",
        str(port),
        "--server.address",
        host,
        *extra,
    ]
    try:
        with socket.socket() as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind((host, port))
    except OSError as exc:
        import errno

        if exc.errno == errno.EADDRINUSE:
            print(
                f"Port {port} is already in use. Stop the other server or choose a different port with --port {port + 1 if port < 65535 else 8501}.",
                file=sys.stderr,
            )
        else:
            print(
                f"Claris could not listen on {host}:{port}. Check the host and choose a port above 1024.",
                file=sys.stderr,
            )
        return 1
    child = subprocess.Popen(command, env=env)
    try:
        with terminal.starting():
            deadline = time.monotonic() + 45
            while child.poll() is None:
                conn = HTTPConnection(local, port, timeout=0.5)
                try:
                    conn.request("GET", "/_stcore/health")
                    if conn.getresponse().read() == b"ok":
                        break
                except (OSError, HTTPException):
                    pass
                finally:
                    conn.close()
                if time.monotonic() > deadline:
                    print(
                        "Claris could not reach the server. Check the address and port.",
                        file=sys.stderr,
                    )
                    return 1
                time.sleep(0.12)
        if child.poll() is not None:
            print(
                "The server stopped before it was ready. Check the settings in claris.toml and the error above.",
                file=sys.stderr,
            )
            return child.returncode or 1
        url = f"http://{local}:{port}"
        address = lan_ip() if host == "0.0.0.0" else None
        terminal.ready(Path(path), url, f"http://{address}:{port}" if address else None)
        if desktop() and not args.no_browser:
            open_url(url)
        return child.wait()
    except KeyboardInterrupt:
        return 130
    finally:
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


def settings(path):
    config = path.with_name("claris.toml")
    if not config.is_file():
        return {}
    with config.open("rb") as source:
        values = tomllib.load(source).get("server", {})
    if not isinstance(values, dict):
        raise TypeError("Use a [server] table in claris.toml.")
    for name, value in values.items():
        if name not in {"port", "network", "open_browser"}:
            raise ValueError(f"Unknown server option {name}")
        if type(value) is not (int if name == "port" else bool):
            raise ValueError(f"Invalid value for {name}")
    return values


def main():
    parser = argparse.ArgumentParser(
        prog="claris",
        description="The application framework for AI workflows. By Aditya Sarode.",
    )
    parser.add_argument("--version", action="version", version="claris " + __version__)
    commands = parser.add_subparsers(dest="command")
    run = commands.add_parser("run", help="Start a chat app")
    run.add_argument("file")
    run.add_argument("--port", type=int)
    hosts = run.add_mutually_exclusive_group()
    hosts.add_argument("--host")
    hosts.add_argument(
        "--network",
        dest="host",
        action="store_const",
        const="0.0.0.0",
        help="Share on your trusted local network",
    )
    run.add_argument("--no-browser", action="store_true")
    run.add_argument(
        "--import-sqlite",
        action="store_true",
        help="Import existing personal SQLite chats on localhost",
    )
    commands.add_parser("docs", help="Open the documentation")
    args, extra = parser.parse_known_args()
    if args.command != "run" and extra:
        parser.error("Unknown arguments")
    if args.command == "docs":
        print(DOCS)
        open_url(DOCS)
        return
    if not args.command:
        welcome()
        parser.print_help()
        return
    path = Path(args.file).expanduser().resolve()
    if path.suffix != ".py" or not path.is_file():
        parser.error("Provide an existing .py file.")
    try:
        compile(path.read_bytes(), str(path), "exec")
    except SyntaxError as exc:
        parser.error(
            f"Python could not read {path.name} at line {exc.lineno}. {exc.msg}. Fix that line and start Claris again."
        )
    try:
        config = settings(path)
    except (ValueError, TypeError, OSError) as exc:
        parser.error(str(exc))
    if args.port is None:
        args.port = config.get("port", 8501)
    args.host = args.host or ("0.0.0.0" if config.get("network") else "127.0.0.1")
    args.no_browser = args.no_browser or not config.get("open_browser", True)
    if not 1 <= args.port <= 65535:
        parser.error("Port must be 1–65535.")
    if args.import_sqlite and (args.host != "127.0.0.1" or extra):
        parser.error(
            "SQLite import requires a private loopback launch without extra server flags."
        )
    welcome(offer=False)
    return launch(path, args, extra)


if __name__ == "__main__":
    sys.exit(main())
