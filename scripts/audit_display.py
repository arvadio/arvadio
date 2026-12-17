"""Compare complete, ordered captures. Never extrapolate a partial run."""

import json
import sys
from collections import Counter
from pathlib import Path

from display_cases import cases
from replay_extended import replay
from score_display import selection


def audit(rows):
    prompts = list(cases())
    if len(rows) != len(prompts):
        raise ValueError(f"Incomplete comparison: {len(rows)} of {len(prompts)}")
    groups = Counter()
    reasons = {}
    for i, (expected, prompt, history) in enumerate(prompts):
        row = rows[i]
        if (row["trial"], row["expected"], row["prompt"], row["history"]) != (
            i,
            expected,
            prompt,
            history,
        ):
            raise ValueError(f"Case or order changed at {i}")
        kind = selection(row["raw"])
        actual = replay(row, False)
        if actual != row["actual"]:
            raise ValueError(
                f"Validation changed at {i}. Replay with the original SDK."
            )
        corrected = replay(row, True)
        groups["correct_selection"] += kind == expected
        groups["capped"] += row["output_tokens"] == 192
        if expected == "text":
            groups["text_cases"] += 1
            groups["text_offered"] += row["offered"]
            groups["text_tool_attempts"] += "<tool_call>" in row["raw"]
            groups["text_rendered"] += actual not in {"empty", "text", "invalid"}
            continue
        groups["display_cases"] += 1
        groups["display_selected"] += kind == expected
        groups["display_first_valid"] += actual not in {"empty", "text", "invalid"}
        groups["display_first_correct_valid"] += actual == expected
        groups["display_after_correct_valid"] += corrected == expected
        if actual == expected:
            continue
        if not row["offered"]:
            reason = "not offered"
        elif kind in (
            "text",
            "empty",
            "malformed",
            "incomplete or multiple",
            "unsupported",
        ):
            reason = kind
        elif kind != expected:
            reason = "wrong component"
        else:
            reason = "validation"
        reasons.setdefault(reason, []).append(i)
    return {"counts": dict(groups), "first_pass_failures": reasons}


if __name__ == "__main__":
    for path in sys.argv[1:]:
        print(
            path,
            json.dumps(
                audit(list(map(json.loads, Path(path).read_text().splitlines()))),
                indent=2,
            ),
        )
