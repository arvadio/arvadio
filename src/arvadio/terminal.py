"""A short startup display that remains readable in logs."""

import os
import time

from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.text import Text

from . import __version__

TAGLINE = "The freedom to build."


def banner(animate=False):
    console = Console(highlight=False)

    def wordmark(name):
        line = Text()
        if console.is_terminal and console.width >= 34:
            line.append("  ◢", style="bold white")
            line.append("◤  ", style="bold #9959ff")
        line.append(name + "  ", style="bold")
        line.append("v" + __version__, style="dim")
        return line

    if animate and console.is_terminal and "NO_COLOR" not in os.environ:
        with Live(
            wordmark(""), console=console, transient=True, refresh_per_second=30
        ) as live:
            for i in range(1, 8):
                live.update(wordmark("Arvadio"[:i]))
                time.sleep(0.026)
    console.print(wordmark("Arvadio"))
    console.print(
        Text(("      " if console.is_terminal else "") + TAGLINE, style="dim")
    )


def ready(path, url, network):
    console = Console(highlight=False)
    table = Table.grid(padding=(0, 2))
    table.add_column(style="dim")
    table.add_column(overflow="fold")
    table.add_row(Text("● Ready", style="bold #90dbc0"), Text(path.name))
    table.add_row("Local", Text(url, style=f"underline link {url}"))
    if network:
        table.add_row("Network", Text(network, style=f"underline link {network}"))
    console.print()
    console.print(table)
    console.print(Text("\nCtrl+C to stop", style="dim"))
