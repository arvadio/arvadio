"""Score complete provider envelopes independently from server acceptance."""

import json
import re
import sys
from collections import Counter
from pathlib import Path


def selection(raw):
    if "<tool_call>" not in raw:
        return "text" if raw.strip() else "empty"
    if raw.count("<tool_call>") != 1 or raw.count("</tool_call>") != 1:
        return "incomplete or multiple"
    try:
        call = json.loads(re.search(r"<tool_call>(.*?)</tool_call>", raw, re.DOTALL)[1])
        if call["name"] != "render_ui":
            return "unsupported"
        args = call["arguments"]
        kind = args.get("spec", args)["type"]
        return kind if isinstance(kind, str) else "invalid type"
    except (ValueError, TypeError, KeyError, AttributeError):
        return "malformed"


def score(path, count=30):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    if [r["trial"] for r in rows] != list(range(count)):
        raise ValueError(f"Expected all {count} trials in order")
    ui = [r for r in rows if r["expected"] != "text"]
    plain = [r for r in rows if r["expected"] == "text"]
    return {
        "unique_prompts": len({r["prompt"] for r in rows}),
        "all": len(rows),
        "correct_selection": sum(selection(r["raw"]) == r["expected"] for r in rows),
        "text_expected": len(plain),
        "text_without_ui": sum(
            selection(r["raw"]) == "text" and r["actual"] == "text" for r in plain
        ),
        "ui_expected": len(ui),
        "ui_offered": sum(r["offered"] for r in ui),
        "ui_selected": sum(selection(r["raw"]) == r["expected"] for r in ui),
        "first_pass_valid": sum(
            r["actual"] not in ("invalid", "text", "empty") for r in ui
        ),
        "first_pass_valid_and_correct": sum(r["actual"] == r["expected"] for r in ui),
        "after_correction": None,
        "ui_output_counts": Counter(selection(r["raw"]) for r in ui),
    }


if __name__ == "__main__":
    for name in sys.argv[1:]:
        if name != "--extended":
            print(
                name,
                json.dumps(
                    score(Path(name), 100 if "--extended" in sys.argv else 30),
                    ensure_ascii=False,
                ),
            )
