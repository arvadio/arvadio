import argparse
import os
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

from . import __version__

DOCS = "https://github.com/adityassarode/claris/tree/main/docs"


def interactive():
    return sys.stdout.isatty() and sys.stdin.isatty() and not os.getenv("CI")


def welcome():
    for letter in "C L A R I S":
        print(letter, end="", flush=True)
        if interactive() and "NO_COLOR" not in os.environ:
            time.sleep(0.012)
    print("  " + __version__ + "\nThe application framework for AI workflows.\n" + DOCS)
    if interactive() and (
        sys.platform in ("darwin", "win32")
        or os.getenv("DISPLAY")
        or os.getenv("WAYLAND_DISPLAY")
    ):
        marker = Path.home() / ".claris" / "welcomed"
        try:
            marker.parent.mkdir(exist_ok=True)
            marker.touch(exist_ok=False)
        except OSError:
            return
        try:
            if input("Open the documentation? [y/N] ").lower() == "y":
                webbrowser.open(DOCS)
        except EOFError:
            return


def main():
    parser = argparse.ArgumentParser(
        prog="claris",
        description="The application framework for AI workflows. By Aditya Sarode.",
    )
    parser.add_argument("--version", action="version", version="claris " + __version__)
    commands = parser.add_subparsers(dest="command")
    run = commands.add_parser("run", help="Start a chat app")
    run.add_argument("file")
    run.add_argument("--port", type=int, default=8501)
    run.add_argument("--host", default="127.0.0.1")
    commands.add_parser("docs", help="Open the documentation")
    args, extra = parser.parse_known_args()
    if args.command != "run" and extra:
        parser.error("Unknown arguments")
    if args.command == "docs":
        print(DOCS)
        webbrowser.open(DOCS)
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
        parser.error(f"Syntax error at line {exc.lineno}")
    welcome()
    env = dict(
        os.environ,
        STREAMLIT_CLIENT_TOOLBAR_MODE="minimal",
        STREAMLIT_BROWSER_GATHER_USAGE_STATS="false",
        STREAMLIT_CLIENT_SHOW_ERROR_DETAILS="none",
        STREAMLIT_SERVER_HEADLESS="true",
        STREAMLIT_THEME_PRIMARY_COLOR="#087e78",
    )
    return subprocess.call(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(path),
            "--server.port",
            str(args.port),
            "--server.address",
            args.host,
            *extra,
        ],
        env=env,
    )


if __name__ == "__main__":
    sys.exit(main())
