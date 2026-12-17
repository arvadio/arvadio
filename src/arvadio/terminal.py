"""Compact launcher with plain text output for redirected logs."""

import os
import time

from rich.cells import cell_len
from rich.console import Console
from rich.live import Live
from rich.text import Text

from . import __version__

TAGLINE = "Build beyond the prototype."


def _write(console, value, style=""):
    if not console.is_terminal or os.getenv("NO_COLOR") is not None:
        style = ""
    value = value.replace("\x1b", "").replace("\r", " ").replace("\n", " ")
    try:
        value.encode(console.encoding)
    except UnicodeEncodeError:
        value = (
            value.replace("…", "...")
            .replace("·", "-")
            .encode(console.encoding, "replace")
            .decode(console.encoding)
        )
    console.print(Text(value, style=style), soft_wrap=True)


def banner(animate=False):
    console = Console(highlight=False)
    if (
        not console.is_terminal
        or console.width < 60
        or console.encoding.lower() in {"ascii", "us-ascii"}
        or "NO_COLOR" in os.environ
    ):
        console.print(f"Arvadio  v{__version__}\n{TAGLINE}")
        return

    def header(color):
        return Text.assemble(
            ("  ◢", "bold #fafafa"),
            ("◤  ", color),
            ("Arvadio", "bold"),
            (f"  v{__version__}   ", "dim"),
            (TAGLINE, "italic #bdb8d3"),
        )

    console.print()
    if animate and "NO_COLOR" not in os.environ and not os.getenv("REDUCE_MOTION"):
        with Live(
            header("#524271"), console=console, transient=True, refresh_per_second=30
        ) as live:
            for color in ("#7550df", "#b391ff", "#e4d6ff"):
                live.update(header(color))
                time.sleep(0.05)
    console.print(header("bold #996bff"))


def ready(
    path,
    url,
    network,
    *,
    personal=False,
    debug=False,
    sharing=False,
    tunnel=False,
    ui="off",
    stream=True,
    threads=True,
    persistence=None,
):
    console = Console(highlight=False)
    narrow = console.width < 64

    def row(label, value):
        indent = "" if narrow else "  "
        pad = 1 if narrow else 16 - cell_len(label)
        if (
            console.is_terminal
            and cell_len(indent + label + value) + pad > console.width
        ):
            _write(console, indent + label, "bold")
            _write(console, value)
        else:
            _write(
                console,
                indent + label + " " * pad + value,
                "bold green" if label == "Ready" else "",
            )

    row("Ready", path.name)
    row("Local", url)
    if network or sharing:
        row("Network", network or "Unavailable")
    else:
        row("Access", "Local only")
    if sharing:
        row("Cloudflare", "Connecting…" if tunnel else "Off")
        _write(console, "Development links expire after one hour.", "yellow")
        _write(
            console,
            "Anyone with the link can run your app and its tools. Keep it private.",
            "yellow",
        )
    if persistence:
        row("History", persistence["history"])
        row("Chat storage", persistence["metadata"])
        row("Checkpoints", persistence["checkpoints"])
    else:
        row(
            "History",
            "Personal database · all local browsers"
            if personal
            else "Separate browser histories",
        )
    row("Streaming", "On" if stream else "Off")
    row("Threads", "On" if threads else "Off")
    mode = getattr(ui, "mode", ui)
    if mode != "off":
        row(
            "Generative UI",
            "Full (experimental previews)" if mode == "full" else "Components",
        )
        row("UI guide", "arvadio docs generative-ui")
    if debug:
        row("Debug", "On · developer details enabled")
    issue = "https://github.com/arvadio/arvadio/issues/new?template=bug.yml"
    if (
        console.is_terminal
        and "NO_COLOR" not in os.environ
        and os.getenv("TERM_PROGRAM") in {"iTerm.app", "WezTerm", "vscode"}
    ):
        _write(console, "Report issue", "bold cyan link " + issue)
    else:
        row("Report issue", issue)
    _write(console, "Ctrl+C to stop    arvadio docs for help", "dim")


def shutdown(*, complete=False):
    console = Console(highlight=False)
    if complete:
        _write(console, "Arvadio stopped.", "bold green")
    else:
        _write(console, "Stopping Arvadio…", "bold cyan")
        _write(console, "Closing connections and finishing active work.", "dim")
