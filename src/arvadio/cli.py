import argparse
import os
import runpy
import socket
import sys
import threading
import tomllib
from pathlib import Path

from . import ConfigurationError, __version__, terminal
from .browser import open_url

DOCS = "https://arvadio.github.io/"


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
        marker = Path.home() / ".arvadio" / "welcomed"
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


def start(agent, host, port, open_browser, options):
    import uvicorn

    from . import create_app

    if "ARVADIO_HOST" not in os.environ:
        terminal.banner(animate=interactive())

    from .sharing import LinkAccess, Links

    host = host or os.getenv("ARVADIO_HOST")
    private = (
        options.get("debug")
        or os.getenv("ARVADIO_DEBUG") == "1"
        or options.get("db") is not None
        or options.get("history") == "local"
    )
    share = options.pop("share", None)
    if share is None:
        share = os.getenv("ARVADIO_SHARE", "auto")
        share = share == "1"
    if options.get("production") is not None:
        raise ValueError(
            "Mount production apps with create_app behind a trusted HTTPS endpoint."
        )
    share = share and not private and host in (None, "", "0.0.0.0")
    host = host or ("0.0.0.0" if share else "127.0.0.1")
    links = Links() if share or host == "0.0.0.0" else None
    port = port or int(os.getenv("ARVADIO_PORT", "8501"))
    if open_browser is None:
        open_browser = desktop() and os.getenv("ARVADIO_BROWSER", "1") == "1"
    if host != "127.0.0.1":
        if options.get("db") is not None or options.get("history") == "local":
            raise ValueError(
                "Personal database history requires 127.0.0.1. Remove db= and use history='browser' with separate storage for LAN access. See https://arvadio.github.io/chat-history/#private-lan"
            )
        options["history"] = "browser"
    if os.environ.get("ARVADIO_DEBUG") == "1":
        options["debug"] = True
    if options.get("debug") and host != "127.0.0.1":
        raise ValueError(
            "Use debug mode only on 127.0.0.1. Turn off network sharing or remove --debug."
        )
    app = create_app(agent, **options)
    persistence = app.state.persistence
    registry = app.state.manager.registry
    if links:
        app = LinkAccess(app, links)
    local = "127.0.0.1" if host == "0.0.0.0" else host
    url = f"http://{local}:{port}"
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((host, port))
            sock.listen(128)
        except OSError as exc:
            import errno

            if exc.errno == errno.EADDRINUSE:
                raise ValueError(
                    f"Port {port} is already in use. Stop the other server or choose --port {port + 1 if port < 65535 else 8501}."
                ) from exc
            raise ValueError(
                "Unable to listen here. Check your server address and port."
            ) from exc

        class DevelopmentServer(uvicorn.Server):
            def handle_exit(self, sig, frame):
                if not self.should_exit:
                    terminal.shutdown()
                super().handle_exit(sig, frame)

        server = DevelopmentServer(
            uvicorn.Config(
                app,
                host=host,
                port=port,
                log_level="warning",
                proxy_headers=False,
                timeout_graceful_shutdown=10,
            )
        )

        def ready():
            import time

            while not server.started:
                if server.should_exit:
                    return
                time.sleep(0.04)
            ip = lan_ip() if host == "0.0.0.0" else None
            network = f"http://{ip}:{port}" if ip else None
            terminal.ready(
                Path(sys.argv[0]),
                url,
                links.link(network) if links and network else network,
                sharing=bool(links),
                tunnel=share,
                personal=options.get("db") is not None
                or options.get("history") == "local",
                debug=options.get("debug", False),
                ui=registry,
                persistence=persistence,
                stream=options.get("stream", True),
                threads=options.get("threads", True),
            )
            if links:
                expiry = threading.Timer(3600, links.close)
                expiry.daemon = True
                expiry.start()
            if share:
                threading.Thread(target=links.connect, args=(url,), daemon=True).start()
            if open_browser:
                open_url(url)

        threading.Thread(target=ready, daemon=True).start()
        try:
            server.run(sockets=[sock])
        except KeyboardInterrupt:
            # Uvicorn replays SIGINT after its shutdown handlers complete.
            if not server.should_exit:
                raise
        finally:
            if links:
                links.close()
            if server.started and server.should_exit:
                terminal.shutdown(complete=True)


def settings(path):
    config = path.with_name("arvadio.toml")
    if not config.is_file():
        return {}
    with config.open("rb") as source:
        values = tomllib.load(source).get("server", {})
    if not isinstance(values, dict):
        raise TypeError("Use a [server] table in arvadio.toml.")
    for name, value in values.items():
        if name not in {"port", "network", "share", "open_browser"}:
            raise ValueError(f"Unknown server option {name}")
        if type(value) is not (int if name == "port" else bool):
            raise ValueError(f"Invalid value for {name}")
    return values


def main():
    parser = argparse.ArgumentParser(
        prog="arvadio",
        description="Arvadio — AI Agent Development Toolkit. Build beyond the prototype.",
        epilog="Try arvadio run app.py or arvadio docs streaming. Use arvadio docs --export guide.md for offline help.",
    )
    parser.add_argument("--version", action="version", version="arvadio " + __version__)
    commands = parser.add_subparsers(dest="command")
    run = commands.add_parser(
        "run",
        help="Start a chat app",
        description="Start on 127.0.0.1:8501 by default. Personal history and debug mode require local access.",
        epilog="Example: arvadio run app.py --port 8700 --no-browser. Anyone with a sharing link can use the app and its tools.",
    )
    run.add_argument("file", help="Python file that calls arvadio.serve")
    run.add_argument("--port", type=int, help="Server port (default 8501)")
    hosts = run.add_mutually_exclusive_group()
    hosts.add_argument("--host", help="127.0.0.1 for local access or 0.0.0.0 for LAN")
    hosts.add_argument(
        "--network",
        dest="host",
        action="store_const",
        const="0.0.0.0",
        help="Share on your trusted local network",
    )
    run.add_argument(
        "--debug",
        action="store_true",
        help="Show local diagnostic locations without exception bodies",
    )
    run.add_argument(
        "--share",
        action=argparse.BooleanOptionalAction,
        help="Create LAN and temporary Cloudflare links. Use --no-share for local only.",
    )
    run.add_argument(
        "--no-browser",
        action="store_true",
        help="Print the URL without opening a browser",
    )
    prompt = commands.add_parser(
        "prompt", help="Print recommended instructions for the standard display catalog"
    )
    prompt.add_argument("mode", choices=("components", "full"))
    docs = commands.add_parser("docs", help="Open the documentation")
    docs.add_argument(
        "topic",
        nargs="?",
        choices=(
            "cli",
            "errors",
            "interactive",
            "streaming",
            "threads",
            "generative-ui",
            "chat-history",
            "first-graph",
            "installation",
        ),
    )
    docs.add_argument(
        "--export",
        type=Path,
        metavar="FILE",
        help="Save offline Markdown for an AI assistant",
    )
    args, extra = parser.parse_known_args()
    if extra:
        parser.error("Unknown arguments")
    if args.command == "prompt":
        terminal.guidance(terminal.Console(highlight=False), args.mode)
        return
    if args.command == "docs":
        if args.export:
            from importlib.resources import files

            guide = (
                files("arvadio").joinpath("assistant.md").read_text(encoding="utf-8")
            )
            try:
                with args.export.open("x", encoding="utf-8") as out:
                    out.write(guide)
            except OSError as exc:
                parser.error(
                    f"Could not save {args.export}: {exc.strerror}. Choose a new writable filename."
                )
            print(
                f"Saved {args.export}. Attach this Markdown file to your AI assistant."
            )
            return
        print(DOCS)
        print(f"Server flags (--host, --share, --debug)  {DOCS}cli/")
        print(f"Error codes  {DOCS}errors/")
        print(f"Graph UI tools  {DOCS}first-graph/#interactive-tools")
        print(f"LAN history  {DOCS}chat-history/#private-lan")
        topic = {"threads": "chat-history", "generative-ui": "interactive"}.get(
            args.topic, args.topic
        )
        if topic:
            print(DOCS + topic + "/")
        open_url(DOCS + (topic + "/" if topic else ""))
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
            f"Python could not read {path.name} at line {exc.lineno}. {exc.msg}. Fix that line and start Arvadio again."
        )
    try:
        config = settings(path)
    except (ValueError, TypeError, OSError) as exc:
        parser.error(str(exc))
    if args.port is None:
        args.port = config.get("port", 8501)
    if args.share is None:
        args.share = config.get("share")
    if args.host is None and "network" in config and args.share is None:
        args.host = "0.0.0.0" if config["network"] else "127.0.0.1"
    args.no_browser = args.no_browser or not config.get("open_browser", True)
    if not 1 <= args.port <= 65535:
        parser.error("Port must be 1–65535.")
    welcome(offer=False)
    os.environ.update(
        ARVADIO_DEBUG="1" if args.debug else "0",
        ARVADIO_HOST=args.host or "",
        ARVADIO_SHARE="auto" if args.share is None else str(int(args.share)),
        ARVADIO_PORT=str(args.port),
        ARVADIO_BROWSER="0" if args.no_browser else "1",
    )
    sys.path.insert(0, str(path.parent))
    try:
        runpy.run_path(str(path), run_name="__main__")
    except ModuleNotFoundError as exc:
        parser.error(f"Install the missing module {exc.name} in your app environment.")
    except Exception as exc:  # noqa: BLE001 - user app errors can include credentials
        from .feedback import diagnosis, diagnostics

        code, hint = diagnosis(exc)
        import traceback

        frames = traceback.extract_tb(exc.__traceback__)
        last = frames[-1]
        if isinstance(exc, ConfigurationError):
            hint = str(exc).removeprefix("CFG01 · ")
        elif Path(last.filename).parent == Path(__file__).parent and type(exc) in (
            TypeError,
            ValueError,
        ):
            hint = str(exc)
        elif isinstance(exc, KeyError) and exc.args in (
            ("CHAT_MODEL",),
            ("EMBEDDING_MODEL",),
        ):
            hint = f"Set {exc.args[0]} before starting the app. See https://arvadio.github.io/providers/"
        elif code == "RUN01":
            hint = (
                "Check the app imports, environment settings and agent configuration."
            )
        if code == "RUN01":
            code = "CFG01"
        frame = next(
            (f for f in reversed(frames) if Path(f.filename).parent == path.parent),
            last,
        )
        location = f"{Path(frame.filename).name} line {frame.lineno}"
        detail = (
            diagnostics(exc)
            if args.debug
            else "Run again with --debug for stack locations."
        )
        parser.exit(2, f"\n{code} · Startup failed at {location}\n{hint}\n{detail}\n")
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
