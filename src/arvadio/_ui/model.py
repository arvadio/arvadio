"""Bind only on compatible model calls. Never modify a compiled graph."""

import logging
import re

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.runnables import RunnableBinding

from .schema import OPS, walk

log = logging.getLogger("arvadio.ui")
INTENT = re.compile(
    r"\b(?:animate|motion|charts?|histograms?|heatmaps?|candlesticks?|graphs?|plots?|trends?|dashboards?|calculat(?:or|e)|investment|mortgage|emi|loans?|tables?|compare|comparison|maps?|forms?|survey|interactive|slider|timeline|checklist|itinerary|planner|document|artifact|diagram|simulation|visuali[sz]\w*|mini[- ]?app|budget|gallery|ui|widget)\b",
    re.IGNORECASE,
)


def relevant(prompt, registry):
    return isinstance(prompt, str) and (
        INTENT.search(prompt)
        or any(k.lower() in prompt.lower() for k in registry.aliases)
    )


def direct(agent):
    return (
        isinstance(agent, BaseChatModel)
        or isinstance(agent, RunnableBinding)
        and isinstance(agent.bound, BaseChatModel)
    )


def instructions(registry, allowed):
    catalog = ", ".join(
        k + ("=" + registry.aliases[k]["description"] if k in registry.aliases else "")
        for k in allowed
    )
    assets = (
        " Assets: " + ",".join(registry.assets)
        if any(k in allowed for k in ("image", "audio", "video", "pdf"))
        else ""
    )
    return (
        "Arvadio UI v1.0. Use render_ui only if useful. Prefer local controls. Include a short text answer. Executable mini-apps unavailable. Use only trusted data. Allowed types: "
        + catalog
        + assets
    )


def tool(allowed):
    hints = [
        "spec: {schema_version:'1.0',id,type,props,children?}. Each child has unique id,type,props. Props: label,text,value,unit."
    ]
    if "chart" in allowed:
        hints.append(
            "chart: kind bar|line|area|pie|scatter|histogram|heatmap|candlestick, xKey,yKey and data records. Histogram bins yKey. Heatmap adds intensity. Candlestick adds open,low,high to yKey close. table: data."
            if "table" in allowed
            else "chart: xKey,yKey,data"
        )
    if "loan_calculator" in allowed:
        hints.append(
            "loan_calculator: principal, annual_interest_percent, tenure_years (integer), currency (ISO)."
        )
    if "form" in allowed:
        hints.append(
            "Inputs: value,min,max,step,required,options. visible_if: checkbox ID. Root form action: submit."
        )
    if "slider" in allowed and "kpi" in allowed:
        hints.append(
            "Numeric inputs: value,min,max,step. kpi expression: postfix array of input IDs, numbers and "
            + ",".join(sorted(OPS))
            + "."
        )
    if "map" in allowed:
        hints.append("map data: lat,lon,label.")
    if any(k in allowed for k in ("image", "audio", "video", "pdf")):
        hints.append("Media: asset ID.")
    return {
        "type": "function",
        "function": {
            "name": "render_ui",
            "description": " ".join(hints),
            "parameters": {
                "type": "object",
                "properties": {
                    "spec": {
                        "type": "object",
                        "properties": {
                            "schema_version": {"type": "string", "enum": ["1.0"]},
                            "id": {"type": "string"},
                            "type": {"type": "string", "enum": list(allowed)},
                            "props": {"type": "object"},
                            "children": {"type": "array", "items": {"type": "object"}},
                        },
                        "required": ["schema_version", "id", "type"],
                    }
                },
                "required": ["spec"],
            },
        },
    }


def select(prompt, allowed, registry):
    """Filter a clear request locally. Ambiguous requests retain the small catalog."""
    if not prompt:
        return allowed
    text = prompt.lower()
    families = [
        (r"loan|mortgage|\bemi\b", {"loan_calculator"}),
        (
            r"investment|budget|math|scientific|formula|equation",
            {"math", "kpi", "number", "slider", "column", "row"},
        ),
        (
            r"dashboard|histogram|heatmap|candlestick|analytics|table|plot|chart|graph|sales|trend",
            {"chart", "table", "column", "row", "grid", "kpi", "card", "tabs"},
        ),
        (
            r"form|survey|checklist",
            {
                "form",
                "number",
                "slider",
                "checkbox",
                "date",
                "select",
                "input",
                "button",
                "column",
            },
        ),
        (r"map|itinerary|route", {"map", "timeline", "column", "table"}),
        (r"document|artifact|draft", {"document", "text", "code"}),
        (
            r"simulation|motion|animate",
            {"motion_app", "math", "kpi", "number", "slider", "chart", "column"},
        ),
    ]
    kinds = set()
    for pattern, group in families:
        if re.search(pattern, text):
            kinds.update(group)
    if not kinds:
        return allowed
    kinds.update(registry.aliases)
    kinds.update(("text", "heading"))
    return tuple(k for k in allowed if k in kinds)


def prepare(model, data, registry, isolated=False, prompt=None):
    allowed = select(prompt, registry.allowed(isolated), registry)
    declarative = tuple(k for k in allowed if k != "motion_app")
    if not allowed:
        return
    kwargs = {}
    if isinstance(model, RunnableBinding):
        kwargs = dict(model.kwargs)
        if model.config or model.config_factories:
            return
        model = model.bound
    existing = kwargs.pop("tools", [])
    if not isinstance(existing, list) or any(
        isinstance(t, dict)
        and t.get("function", {}).get("name") in ("render_ui", "create_mini_app")
        for t in existing
    ):
        return
    if isinstance(data, str):
        messages = [HumanMessage(content=data)]
    elif isinstance(data, list) and all(isinstance(m, BaseMessage) for m in data):
        messages = data.copy()
    elif hasattr(data, "to_messages"):
        messages = data.to_messages()
    else:
        return
    prefix = instructions(registry, declarative)
    tools = [tool(declarative)] if declarative else []
    if "motion_app" in allowed:
        prefix += " For motion simulations only, create_mini_app supports a restricted numeric path. Prefer declarative controls."
        tools.append(
            {
                "type": "function",
                "function": {
                    "name": "create_mini_app",
                    "description": "Animate a point using 2–60 [x,y] coordinate pairs from 0 to 100. No scripts or network.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "points": {
                                "type": "array",
                                "items": {"type": "array", "items": {"type": "number"}},
                            },
                            "seconds": {"type": "number"},
                            "label": {"type": "string"},
                        },
                        "required": ["points", "seconds", "label"],
                    },
                },
            }
        )
    if messages and isinstance(messages[0], SystemMessage):
        if not isinstance(messages[0].content, str):
            return
        messages[0] = messages[0].model_copy(
            update={"content": messages[0].content + "\n" + prefix}
        )
    else:
        messages.insert(0, SystemMessage(content=prefix))
    try:
        bound = model.bind_tools([*existing, *tools], **kwargs)
    except (TypeError, NotImplementedError, ValueError):
        log.warning("This model cannot bind UI tools. Continuing with text.")
        return
    return bound, messages, allowed


def surface(message, registry, allowed, execution, index):
    calls = [
        c for c in message.tool_calls if c["name"] in ("render_ui", "create_mini_app")
    ]
    if not calls:
        return
    if len(calls) != 1:
        raise ValueError("Use a single root")
    args = calls[0]["args"]
    if calls[0]["name"] == "create_mini_app":
        raw = {
            "schema_version": "1.0",
            "id": "motion",
            "type": "motion_app",
            "props": {
                "label": args["label"],
                "source": {k: v for k, v in args.items() if k != "label"},
            },
        }
    else:
        raw = args["spec"]
        if raw.get("type") == "motion_app":
            raise ValueError("Invalid tool")
    tree, _ = registry.parse(raw, allowed)
    return {
        "spec": tree.model_dump(mode="json", exclude_none=True, exclude_unset=True),
        "message_id": "m" + execution,
        "index": index,
        "revision": 0,
        "state": {},
        "types": {
            n.id: registry.aliases.get(n.type, {}).get("renderer", n.type)
            for n in walk(tree)
        },
    }


def stream(prepared, config, registry, execution, index, results, stop):
    bound, messages, allowed = prepared
    response = None
    for chunk in bound.stream(messages, config):
        if stop.drain_requested:
            return
        response = chunk if response is None else response + chunk
        if chunk.text:
            yield str(chunk.text)
    if response is None:
        return
    try:
        if response.invalid_tool_calls:
            raise ValueError("Malformed arguments")
        item = surface(response, registry, allowed, execution, index)
        if item:
            results.append(item)
            if not response.text:
                yield item["spec"].get("props", {}).get("label") or "Interactive result"
        elif response.tool_calls and not response.text:
            yield "A business tool needs an agent to handle this request."
    except (ValueError, TypeError, KeyError, RecursionError, AttributeError):
        results.append(None)
        yield "\n\nThis interactive response could not be displayed. Ask for a text summary."
