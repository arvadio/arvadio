"""Build one release without disturbing older documentation directories."""

import subprocess
import sys
from pathlib import Path

from claris import __version__

root = Path(__file__).resolve().parents[1]
output = root / "build" / "guides"
subprocess.run(
    [
        sys.executable,
        "-m",
        "mkdocs",
        "build",
        "--strict",
        "--site-dir",
        str(output / __version__),
    ],
    cwd=root,
    check=True,
)
versions = sorted(
    (
        p
        for p in output.iterdir()
        if p.is_dir() and all(s.isdecimal() for s in p.name.split("."))
    ),
    key=lambda p: tuple(map(int, p.name.split("."))),
    reverse=True,
)
links = "".join(f'<li><a href="{p.name}/">Claris {p.name}</a></li>' for p in versions)
(output / "index.html").write_text(
    f'<!doctype html><html lang="en"><title>Claris releases</title><h1>Claris guides</h1><ul>{links}</ul></html>',
    encoding="utf8",
)
