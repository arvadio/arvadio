"""Collect installed production web dependency notices from the npm lock."""

import json
from pathlib import Path

web = Path("web")
lock = json.loads((web / "package-lock.json").read_text())
groups = {}
summary = [
    "# Third-party notices",
    "The web client includes code and fonts from the following npm dependency tree. This conservative inventory also includes dependencies removed by bundling. Python dependencies install separately and retain their own licenses.",
]
missing = []
for name, pkg in sorted(lock["packages"].items()):
    if not name or pkg.get("dev"):
        continue
    folder = web / name
    key = name.split("node_modules/")[-1] + "@" + pkg["version"]
    summary.append(f"- {key} · {pkg.get('license', 'review required')}")
    files = [
        f
        for f in folder.iterdir()
        if f.is_file()
        and f.name.lower().split(".")[0].split("-")[0]
        in ("license", "licence", "notice", "copying", "ofl")
    ]
    if not files:
        missing.append(key)
    for file in sorted(files):
        text = "\n".join(
            line.rstrip()
            for line in file.read_text(errors="replace").strip().splitlines()
        )
        groups.setdefault(text, []).append(key)
if missing:
    summary.append(
        "\nNo standalone notice shipped for "
        + ", ".join(missing)
        + ". Consult the package metadata and review before redistribution."
    )
for text, keys in groups.items():
    summary.extend(["", "## " + ", ".join(keys), "", "~~~~text", text, "~~~~"])
Path("THIRD_PARTY_NOTICES.md").write_text("\n".join(summary) + "\n")
print("Review packages without standalone notices:", missing)
