"""Closed v1 vocabulary. No model-provided handlers, markup or remote URLs."""

import json
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Name = Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_-]{0,47}$")]
Number = Annotated[float, Field(ge=-1e14, le=1e14)]
Text = Annotated[str, Field(max_length=4096)]
Value = Number | Text | bool
LAYOUT = ("row", "column", "grid", "card", "tabs", "form")
FIELDS = ("number", "slider", "select", "checkbox", "date", "input", "document")
KINDS = (
    LAYOUT
    + FIELDS
    + (
        "heading",
        "text",
        "kpi",
        "chart",
        "table",
        "loan_calculator",
        "button",
        "map",
        "timeline",
        "image",
        "audio",
        "video",
        "pdf",
        "code",
        "diagram",
        "math",
        "product",
    )
)
OPS = {
    "add",
    "subtract",
    "multiply",
    "divide",
    "power",
    "min",
    "max",
    "sqrt",
    "sin",
    "cos",
}


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Scene(Strict):
    """Finite, numeric motion source for a script-free document."""

    points: list[tuple[float, float]] = Field(min_length=2, max_length=60)
    seconds: float = Field(gt=0.2, le=15)

    @field_validator("points", mode="before")
    @classmethod
    def check_points(cls, value):
        if not isinstance(value, list) or len(value) > 60:
            raise ValueError("Invalid path")
        for pair in value:
            if (
                not isinstance(pair, list)
                or len(pair) != 2
                or any(type(v) not in (int, float) or not 0 <= v <= 100 for v in pair)
            ):
                raise ValueError("Use normalized coordinates")
        return [tuple(pair) for pair in value]


class Props(Strict):
    html: str | None = Field(default=None, min_length=1, max_length=30000)
    source: Scene | None = None
    label: Text | None = None
    text: Text | None = None
    value: Value | None = None
    min: Number | None = None
    max: Number | None = None
    step: Number = Field(default=1, gt=0)
    options: list[Text] = Field(default_factory=list, max_length=40)
    kind: Literal[
        "bar", "line", "area", "scatter", "pie", "histogram", "heatmap", "candlestick"
    ] = "bar"
    xKey: Name | None = None
    yKey: Name | None = None
    data: list[dict[Name, Value]] = Field(default_factory=list, max_length=300)
    currency: str = Field(default="USD", pattern="^[A-Z]{3}$")
    principal: float = Field(default=100000, gt=0, le=1e12)
    annual_interest_percent: float = Field(default=5, ge=0, le=100)
    tenure_years: int = Field(default=10, ge=1, le=100)
    unit: Text | None = None
    required: bool = False
    visible_if: Name | None = None
    bind: Name | None = None
    expression: list[Name | Number] = Field(default_factory=list, max_length=32)
    asset: Name | None = None
    action: Literal["submit"] | None = None


class Node(Strict):
    id: Name
    type: Name
    props: Props = Field(default_factory=Props)
    children: list["Node"] = Field(default_factory=list, max_length=16)


class Spec(Node):
    schema_version: Literal["1.0"]


class Event(Strict):
    schema_version: Literal["1.0"]
    message_id: Name
    component_id: Name
    payload: dict[Name, Value] = Field(max_length=48)
    revision: int = Field(ge=0)


class Action(Event):
    action_id: Literal["submit"]
    confirmed: Literal[True]


def walk(root, depth=0):
    if depth > 5:
        raise ValueError("Too deep")
    yield root
    for item in root.children:
        yield from walk(item, depth + 1)


class DisplayIssue(ValueError):
    """Only static field names and numeric positions may appear in the message."""


def check_chart(node, path):
    props = node.props
    for key in ("xKey", "yKey", "data"):
        if not getattr(props, key):
            raise DisplayIssue(
                f"Bad series · {path}.props.{key} is required. Supply axis keys and a nonempty array of records."
            )
    for i, record in enumerate(props.data):
        row = f"{path}.props.data[{i}]"
        if props.xKey not in record:
            raise DisplayIssue(f"Bad series · {row} needs a field matching xKey.")
        if type(record.get(props.yKey)) is not float:
            actual = (
                type(record[props.yKey]).__name__ if props.yKey in record else "missing"
            )
            raise DisplayIssue(
                f"Bad series · {row} needs a numeric field matching yKey. Received {actual}. Use a number such as 12."
            )
        if props.kind == "heatmap" and type(record.get("intensity")) is not float:
            raise DisplayIssue(f"{row}.intensity must be numeric for a heatmap.")


def validate(raw, allowed, aliases, assets):
    if len(json.dumps(raw, allow_nan=False).encode()) > 32768:
        raise ValueError("Too large")
    tree = Spec.model_validate(raw)
    nodes = list(walk(tree))
    ids = {n.id for n in nodes}
    if (
        len(nodes) > 48
        or len(ids) != len(nodes)
        or ids & (OPS | {"constructor", "prototype", "toString", "valueOf"})
    ):
        raise ValueError("Invalid identifiers")
    fields = {}
    paths = {tree.id: "spec"}
    for n in nodes:
        for i, child in enumerate(n.children):
            paths[child.id] = f"{paths[n.id]}.children[{i}]"
        if n.type not in allowed:
            raise ValueError("Unsupported component")
        kind = aliases.get(n.type, {}).get("renderer", n.type)
        p = n.props
        if (kind == "custom_app") != (p.html is not None) or (
            kind == "custom_app"
            and (
                n is not tree
                or n.children
                or not p.html.strip()
                or not p.label
                or not p.label.strip()
            )
        ):
            raise ValueError("Custom apps need a label and standalone HTML")
        if (kind == "motion_app") != bool(p.source) or (
            kind == "motion_app" and n is not tree
        ):
            raise ValueError("Invalid motion source")
        if kind == "map" and (
            not p.data
            or any(
                type(r.get("lat")) is not float
                or type(r.get("lon")) is not float
                or abs(r["lat"]) > 90
                or abs(r["lon"]) > 180
                for r in p.data
            )
        ):
            raise ValueError("Invalid location")
        if kind == "button" and not p.action or p.action and n is not tree:
            raise ValueError("Use one root action")
        if kind == "table" and len({k for row in p.data for k in row}) > 24:
            raise ValueError("Too many columns")
        if n.children and kind not in LAYOUT:
            raise ValueError("Unexpected children")
        if kind in ("image", "audio", "video", "pdf") and p.asset not in assets:
            raise ValueError("Unknown asset")
        if kind == "select" and not p.options:
            raise ValueError("No choices")
        if kind == "chart":
            check_chart(n, paths[n.id])
        if kind == "chart" and p.kind == "candlestick":
            for r in p.data:
                if any(
                    type(r.get(k)) is not float for k in ("low", "high", "open")
                ) or not (
                    r["low"] <= r["open"] <= r["high"]
                    and r["low"] <= r[p.yKey] <= r["high"]
                ):
                    raise ValueError("Invalid price range")
        if p.action and kind not in ("button", "form"):
            raise ValueError("Invalid action")
        if p.min is not None and p.max is not None and p.min > p.max:
            raise ValueError("Invalid bounds")
        if kind in FIELDS:
            fields[n.id] = (kind, p)
            if p.value is not None:
                check_value(kind, p, p.value)
        if kind == "loan_calculator":
            for suffix, lo, hi in [
                ("amount", 0.01, 1e12),
                ("rate", 0, 100),
                ("years", 1, 100),
            ]:
                key = n.id + "_" + suffix
                if key in ids or len(key) > 48:
                    raise ValueError("Invalid loan ID")
                fields[key] = ("number", Props(min=lo, max=hi))
    if len(fields) > 48:
        raise ValueError("Too many inputs")
    for n in nodes:
        p = n.props
        for key in (p.visible_if, p.bind):
            if key and key not in fields:
                raise ValueError("Invalid binding")
        size = 0
        for token in p.expression:
            if token in OPS:
                count = 1 if token in ("sqrt", "sin", "cos") else 2
                if size < count:
                    raise ValueError("Invalid formula")
                size += 1 - count
            elif (
                type(token) is float
                or token in fields
                and fields[token][0] in ("slider", "number")
            ):
                size += 1
            else:
                raise ValueError("Only numeric input references are allowed")
        if p.expression and size != 1:
            raise ValueError("Incomplete formula")
    return tree, fields


def check_value(kind, p, v):
    if kind in ("number", "slider"):
        if (
            type(v) is not float
            or (p.min is not None and v < p.min)
            or (p.max is not None and v > p.max)
        ):
            raise ValueError("Outside range")
    elif kind == "checkbox":
        if type(v) is not bool:
            raise ValueError("Expected boolean")
    elif not isinstance(v, str) or kind == "select" and v not in p.options:
        raise ValueError("Invalid choice")
    elif kind == "date" and v:
        from datetime import date

        try:
            if date.fromisoformat(v).isoformat() != v:
                raise ValueError
        except ValueError:
            raise ValueError("Use a calendar date in YYYY-MM-DD format.") from None


def check_state(fields, state, submit=False):
    if len(json.dumps(state)) > 12000:
        raise ValueError("State too large")
    for key, v in state.items():
        if key not in fields:
            raise ValueError("Unknown input")
        check_value(*fields[key], v)
    if submit:
        for key, (_, p) in fields.items():
            if (
                p.required
                and (not p.visible_if or state.get(p.visible_if))
                and state.get(key) in (None, "")
            ):
                raise ValueError("Missing required input")
