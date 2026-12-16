"""Bind only on compatible model calls. Never modify a compiled graph."""

import logging
import re
from contextvars import ContextVar
from typing import Literal

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.messages.utils import convert_to_messages
from langchain_core.runnables import RunnableBinding

from .capabilities import Registry
from .schema import OPS, walk

disabled = Registry("off", {}, {}, None, None)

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
        "Arvadio UI v1.0. Use render_ui only if useful. Prefer local controls. Never emit HTML, React or JSON for UI. Include a short text answer. Executable mini-apps unavailable. Use only trusted data. Allowed types: "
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


def definitions(allowed):
    declarative = tuple(k for k in allowed if k != "motion_app")
    tools = [tool(declarative)] if declarative else []
    if "motion_app" in allowed:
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
    return tools


def get_tools(mode: Literal["off", "components", "full"] | None = None) -> list[dict]:
    """Return fresh LangChain function definitions for a model you own."""
    active = runtime.get()
    if mode is None:
        mode = active[0].mode if active else "components"
    registry = Registry(mode, {}, {}, None, None)
    if active:
        return (
            definitions(active[0].allowed(active[1] and mode == "full"))
            if mode != "off"
            else []
        )
    return definitions(registry.allowed(mode == "full"))


UI_NAMES = {"render_ui", "create_mini_app"}
runtime = ContextVar("arvadio_ui_runtime", default=None)
TEXT_ONLY = (
    "Answer the original question in plain text. Do not call tools or write UI code."
)


def prebound(model):
    return isinstance(model, RunnableBinding) and any(
        isinstance(t, dict) and t.get("function", {}).get("name") in UI_NAMES
        for t in model.kwargs.get("tools", []) or []
    )


def text_model(model):
    if not prebound(model):
        return model
    # Do not re-send a rejected tool definition or force tool choice on retry.
    return model.model_copy(
        update={
            "kwargs": {
                k: v
                for k, v in model.kwargs.items()
                if k not in ("tools", "tool_choice", "parallel_tool_calls")
            }
        }
    )


def ui_call(message):
    return isinstance(message, AIMessage) and any(
        c.get("name") in UI_NAMES
        for c in [*message.tool_calls, *message.invalid_tool_calls]
    )


def final_ui(message):
    if not isinstance(message, AIMessage):
        return None
    if isinstance(message.response_metadata.get("arvadio_ui"), list):
        return message.model_copy(
            update={"tool_calls": message.response_metadata["arvadio_ui"]}
        )
    if ui_call(message):
        return message
    return None


def render_message(message, registry, sandbox, execution, index, results):
    reply = final_ui(message)
    if reply is None:
        return False
    if not reply.tool_calls and not reply.invalid_tool_calls:
        return True
    try:
        if reply.invalid_tool_calls:
            raise ValueError("Malformed arguments")
        item = surface(reply, registry, registry.allowed(sandbox), execution, index)
        if item:
            results.append(item)
    except (ValueError, TypeError, KeyError, RecursionError, AttributeError) as exc:
        report(exc)
    return True


def report(exc):
    from pydantic import ValidationError

    from ..feedback import diagnostics

    reason = type(exc).__name__
    status = getattr(exc, "status_code", None)
    if isinstance(status, int):
        reason += f" HTTP {status}"
        if "tool_use_failed" in str(exc):
            reason += " tool_use_failed"
        elif rejected(exc):
            reason += " rejected tool schema"
    if isinstance(exc, ValidationError) and exc.error_count():
        first = exc.errors(
            include_input=False, include_url=False, include_context=False
        )[0]
        path = ".".join(
            str(v)
            for v in first["loc"]
            if v
            in (
                "spec",
                "type",
                "props",
                "id",
                "children",
                "schema_version",
                "data",
                "value",
                "points",
            )
            or isinstance(v, int)
        )
        reason += f" {path} ({first['type']})"
    elif (
        isinstance(exc, KeyError)
        and exc.args
        and exc.args[0] in ("label", "spec", "type", "id")
    ):
        reason += f" missing {exc.args[0]}"
    elif isinstance(exc, ValueError) and str(exc) in {
        "Unsupported component",
        "Bad series",
        "Malformed arguments",
        "Invalid tool",
        "Use a single root",
        "Invalid price range",
        "Invalid identifiers",
    }:
        reason += " " + str(exc)
    note = "UI01 · " + reason + " · UI tool unavailable. Using text."
    active = runtime.get()
    if active:
        active[2](note)
    log.warning("%s%s", note, "\n" + diagnostics(exc) if active and active[3] else "")


def rejected(exc):
    # Never retry quota, authentication, transport or general graph failures.
    status = getattr(exc, "status_code", None)
    return (
        status in (400, 422)
        or (status is None and isinstance(exc, (TypeError, ValueError)))
    ) and any(
        term in str(exc).lower()
        for term in ("tool", "schema", "function", "render_ui", "create_mini_app")
    )


def invoke_ui(
    model,
    messages,
    *,
    mode: Literal["off", "components", "full"] | None = None,
    config=None,
) -> AIMessage:
    """Call one unbound chat model in a graph node. Retry rejected UI only as text."""
    if mode is None:
        mode = active[0].mode if (active := runtime.get()) else "components"
    if mode not in ("off", "components", "full"):
        raise ValueError("Choose off, components or full.")
    active = runtime.get()
    registry, sandbox = (
        active[:2] if active else (Registry(mode, {}, {}, None, None), mode == "full")
    )
    if mode == "off" or registry.mode == "off":
        return model.invoke(messages, config=config)
    if not isinstance(messages, str):
        messages = (
            messages.to_messages()
            if hasattr(messages, "to_messages")
            else convert_to_messages(messages)
        )
    prepared = prepare(model, messages, registry, sandbox and mode == "full")
    if not prepared:
        return model.invoke(messages, config=config)
    bound, enhanced, allowed = prepared
    try:
        reply = bound.invoke(enhanced, config=config)
    except Exception as exc:
        if not rejected(exc):
            raise
        report(exc)
    else:
        if not ui_call(reply) and not reply.invalid_tool_calls:
            return reply.model_copy(
                update={
                    "response_metadata": {**reply.response_metadata, "arvadio_ui": []}
                }
            )
        if any(c["name"] not in UI_NAMES for c in reply.tool_calls):
            return reply
        try:
            if reply.invalid_tool_calls:
                raise ValueError("Malformed arguments")
            item = surface(reply, registry, allowed, "preview", 0)
        except (ValueError, TypeError, KeyError, RecursionError, AttributeError) as exc:
            report(exc)
            item = None
        if item or reply.text:
            # Keep UI metadata out of provider tool-call history on subsequent turns.
            return AIMessage(
                content=reply.text
                or item["spec"].get("props", {}).get("label")
                or "Interactive result",
                id=reply.id,
                usage_metadata=reply.usage_metadata,
                response_metadata={
                    **reply.response_metadata,
                    "arvadio_ui": reply.tool_calls if item else [],
                },
            )
    original = (
        [HumanMessage(content=messages)]
        if isinstance(messages, str)
        else list(messages)
    )
    answer = text_model(model).invoke(
        [*original, HumanMessage(content=TEXT_ONLY)], config=config
    )
    return answer.model_copy(
        update={"response_metadata": {**answer.response_metadata, "arvadio_ui": []}}
    )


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
    if not isinstance(existing, list):
        return
    existing = [
        t
        for t in existing
        if not (isinstance(t, dict) and t.get("function", {}).get("name") in UI_NAMES)
    ]
    if isinstance(data, str):
        messages = [HumanMessage(content=data)]
    elif isinstance(data, list) and all(isinstance(m, BaseMessage) for m in data):
        messages = data.copy()
    elif hasattr(data, "to_messages"):
        messages = data.to_messages()
    else:
        return
    prefix = instructions(registry, declarative)
    tools = definitions(allowed)
    if "motion_app" in allowed:
        prefix += (
            " For motion only, create_mini_app supports a restricted numeric path."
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
    except (TypeError, NotImplementedError, ValueError) as exc:
        report(exc)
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


def stream(prepared, config, registry, execution, index, results, stop, fallback=None):
    bound, messages, allowed = prepared
    response = None
    try:
        for chunk in bound.stream(messages, config):
            if stop.drain_requested:
                return
            response = chunk if response is None else response + chunk
            if chunk.text:
                yield str(chunk.text)
    except Exception as exc:
        if not rejected(exc):
            raise
        report(exc)
    else:
        if response is None:
            return
        try:
            if response.invalid_tool_calls:
                raise ValueError("Malformed arguments")
            item = surface(response, registry, allowed, execution, index)
            if item:
                results.append(item)
                if not response.text:
                    yield (
                        item["spec"].get("props", {}).get("label")
                        or "Interactive result"
                    )
            elif response.tool_calls and not response.text:
                yield "A business tool needs an agent to handle this request."
            return
        except (ValueError, TypeError, KeyError, RecursionError, AttributeError) as exc:
            report(exc)
    if fallback and not stop.drain_requested and not (response and response.text):
        model, original = fallback
        source = (
            original.to_messages()
            if hasattr(original, "to_messages")
            else (
                [HumanMessage(content=original)]
                if isinstance(original, str)
                else list(original)
            )
        )
        for chunk in text_model(model).stream(
            [*source, HumanMessage(content=TEXT_ONLY)], config
        ):
            if stop.drain_requested:
                return
            if chunk.text:
                yield str(chunk.text)


def ui(model):
    """Wrap a LangChain model once. Use normal invoke/ainvoke and inherit serve's mode."""
    from langchain_core.runnables import RunnableLambda

    def respond(messages, config):
        return invoke_ui(model, messages, config=config)

    return RunnableLambda(respond)
