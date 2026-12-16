"""Compact launcher with plain text output for redirected logs."""

import os
import time

from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.text import Text

from . import __version__

TAGLINE = "Build beyond the prototype."


def banner(animate=False):
    console = Console(highlight=False)
    if not console.is_terminal or console.width < 44:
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
):
    console = Console(highlight=False)
    table = Table.grid(padding=(0, 3), pad_edge=True)
    table.add_column(style="#aaa6b8")
    table.add_column(overflow="fold")
    table.add_row(Text("● Ready", style="bold #90dbc0"), Text(path.name, style="bold"))
    table.add_row("  Local", Text(url, style=f"underline link {url}"))
    if not sharing:
        table.add_row("  Network", Text(network or "Off · local only"))
        table.add_row("  Cloudflare", "Off · local or LAN only")
    table.add_row(
        "  History",
        "Personal database · all local browsers"
        if personal
        else "Separate browser histories",
    )
    if ui != "off":
        table.add_row(
            "  UI tools",
            Text(f'{ui} · In graph nodes use arvadio.get_tools(mode="{ui}")'),
        )
        table.add_row(
            "  Guide", Text("https://arvadio.github.io/first-graph/#interactive-tools")
        )
    if debug:
        table.add_row("  Debug", "Enabled · stack locations visible")
    console.print()
    console.print(table)
    if sharing:
        print(
            "   Network      " + (network or "Unavailable · check your network"),
            flush=True,
        )
        print(
            "   Cloudflare   Connecting…" if tunnel else "   Cloudflare   Off",
            flush=True,
        )
        print("   Development links expire after one hour.", flush=True)
        print(
            "   Anyone with a complete link can run your app and use its tools. Keep links private.",
            flush=True,
        )
    console.print(
        Text("   Ctrl+C  Stop server    ·    arvadio docs  Open guides\n", style="dim")
    )
