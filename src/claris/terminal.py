"""Claris launch display. Redirected output stays plain and machine-readable."""

import os
import time
from contextlib import nullcontext

from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from . import __version__

TAGLINE = "The application framework for AI workflows."
ACCENT = "#b9b4ff"


def banner(animate=False):
    console = Console(highlight=False)
    title = Text("Claris  ", style="bold")
    title.append(f"v{__version__}", style="dim")
    if not console.is_terminal or console.width < 46:
        console.print(title)
        console.print(TAGLINE)
        return

    def frame(mark):
        heading = Text.assemble(
            (mark + "  ", f"bold {ACCENT}"),
            ("Claris", "bold #fafafa"),
            (f"  v{__version__}", "dim"),
        )
        return Panel(
            Group(heading, Text("   " + TAGLINE, style="dim")),
            border_style="#7572aa",
            padding=(1, 2),
            width=min(console.width, 65),
        )

    if animate and "NO_COLOR" not in os.environ:
        with Live(
            frame("·"), console=console, refresh_per_second=24, transient=True
        ) as live:
            for symbol in ("·", "✧", "✦", "◌", "◔", "◕"):
                live.update(frame(symbol))
                time.sleep(0.055)
    console.print(frame("◉"))


def starting():
    console = Console()
    if not console.is_terminal or os.getenv("CI") or "NO_COLOR" in os.environ:
        return nullcontext()
    return console.status("Starting your app", spinner="dots", spinner_style=ACCENT)


def ready(path, url, network):
    console = Console(highlight=False)
    table = Table.grid(padding=(0, 2))
    table.add_column(style="dim")
    table.add_column(overflow="fold")
    table.add_row(Text("● Ready", style="bold #79dfb3"), Text(path.name))
    table.add_row("Local", Text(url, style=f"underline link {url}"))
    if network:
        table.add_row("Network", Text(network, style=f"underline link {network}"))
    if console.is_terminal and console.width >= 52:
        console.print(
            Panel(
                table,
                title=Text(" Development server ", style="dim"),
                title_align="left",
                padding=(0, 2),
                width=min(console.width, 65),
                border_style="#444558",
            )
        )
    else:
        console.print(table)
    console.print(Text("\nCtrl+C to stop", style="dim"))
