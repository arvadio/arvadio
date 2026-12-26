"""A schema-valid chart is not evidence that the requested facts were preserved."""

import json
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    ("rows", "expected"),
    [
        ([("North", 0), ("South", 51)], True),
        ([("South", 51), ("North", 0)], True),
        ([("North", False), ("South", 51)], False),
        ([("North", 51), ("South", 0)], False),
        ([("North", 0), ("North", 51)], False),
        ([("North", 0)], False),
    ],
)
def test_branch_chart_evidence(monkeypatch, rows, expected):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from replay_extended import matches_request

    args = {
        "type": "chart",
        "xKey": "site",
        "yKey": "count",
        "data": [{"site": x, "count": y} for x, y in rows],
    }
    body = json.dumps({"name": "render_ui", "arguments": args})
    capture = {"trial": 1, "expected": "chart", "raw": f"<tool_call>{body}</tool_call>"}
    assert matches_request(capture, "chart") is expected
