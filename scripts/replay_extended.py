"""Replay the flat contract against captured envelopes. No model or agent calls."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from langchain_core.messages import AIMessage

from arvadio import Display
from arvadio._ui.capabilities import Registry
from arvadio._ui.model import select, surface


def replay(row, correct):
    reg = Registry("components", {}, {}, None, None)
    reg.display = Display(
        mode="components", tool_schema="simple", drop_table_chart_hints=correct
    )
    prompt = row["prompt"]
    # Reproduce the original exposure decision, even after routing evolves.
    allowed = (
        tuple(row["allowed"])
        if "allowed" in row
        else (select(prompt, reg.allowed(), reg) if row["offered"] else ())
    )
    if bool(allowed) != row["offered"]:
        raise ValueError(f"Routing changed on trial {row['trial']}")
    raw = row["raw"]
    if "<tool_call>" not in raw:
        return "text" if raw.strip() else "empty"
    try:
        calls = [
            json.loads(v)
            for v in re.findall(r"<tool_call>(.*?)</tool_call>", raw, re.DOTALL)
        ]
        reply = AIMessage(
            content="",
            tool_calls=[
                {"name": c["name"], "args": c["arguments"], "id": str(i)}
                for i, c in enumerate(calls)
            ],
        )
        spec = surface(reply, reg, allowed, "local", 0)["spec"]
    except (ValueError, KeyError, TypeError, AttributeError):
        return "invalid"
    if (
        correct
        and row["actual"] == "invalid"
        and (
            len(calls) != 1
            or spec["type"] != "table"
            or spec["props"]["data"] != calls[0]["arguments"]["data"]
        )
    ):
        raise ValueError("Unexpected correction")
    return spec["type"]


def matches_request(row, kind):
    """Check English chart data, form controls and table values independently of wire validity."""
    if kind != row["expected"]:
        return False
    from display_cases import DOMAINS

    i = row["trial"] // 5
    _, name, date = DOMAINS[i]
    args = json.loads(row["raw"].split("<tool_call>")[1].split("</tool_call>")[0])[
        "arguments"
    ]
    if kind == "form":
        fields = [
            (f["label"].casefold(), f["type"], f.get("required", False))
            for f in args["fields"]
        ]
        return (
            len(fields) == 3
            and (name.casefold(), "input", True) in fields
            and (date.casefold(), "date", False) in fields
            and any(
                label in {"reminder", "reminder checkbox"}
                and control == "checkbox"
                and not required
                for label, control, required in fields
            )
        )
    a, b = i * 3, 51 - i
    data = args["data"]
    if kind == "chart":
        x, y = args.get("xKey"), args.get("yKey")
        return (
            args.get("kind", "bar") == "bar"
            and x != y
            and len(data) == 2
            and all(
                any(
                    row.get(x) == branch
                    and type(row.get(y)) in (int, float)
                    and row[y] == count
                    for row in data
                )
                for branch, count in [("North", a), ("South", b)]
            )
        )
    return len(data) == 2 and all(
        any(
            branch in r.values()
            and r.get("confirmed") == confirmed
            and r.get("pending") == pending
            and len(r) == 3
            for r in data
        )
        for branch, confirmed, pending in [("North", a, b), ("South", b, 0)]
    )


def main(path):
    counts = {}
    recovered = []
    semantic = {"form": [], "table": [], "chart": []}
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    if [r["trial"] for r in rows] != list(range(100)):
        raise ValueError("Expected all 100 trials in order")
    for r in rows:
        before = replay(r, False)
        if before != r["actual"]:
            raise ValueError(f"First pass changed on trial {r['trial']}")
        after = replay(r, True)
        if before != after:
            recovered.append(r["trial"])
        expected = r["expected"]
        if r["trial"] < 50 and expected in semantic and matches_request(r, after):
            semantic[expected].append(r["trial"])
        group = counts.setdefault(expected, Counter())
        group.update(
            total=1,
            offered=int(r["offered"]),
            first=int(before == expected),
            after=int(after == expected),
        )
    print(
        json.dumps(
            {
                "groups": counts,
                "changed": recovered,
                "english_field_or_row_checks": semantic,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
