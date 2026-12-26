"""Bind only on compatible model calls. Never modify a compiled graph."""

import logging
import re
from collections.abc import Callable
from contextvars import ContextVar
from typing import Literal, NamedTuple

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.messages.utils import convert_to_messages
from langchain_core.runnables import RunnableBinding
from langgraph.runtime import RunControl

from . import simple
from .capabilities import Registry
from .schema import OPS, DisplayIssue, Props, walk

disabled = Registry("off", {}, {}, None, None)

log = logging.getLogger("arvadio.ui")
INTENT = re.compile(
    r"\b(?:figures?|animate|motion|charts?|histograms?|heatmaps?|candlesticks?|graphs?|plots?|trends?|dashboards?|calculat(?:or|e)|investment|mortgage|emi|loans?|tables?|compare|comparison|maps?|forms?|survey|interactive|slider|timeline|checklist|itinerary|planner|document|artifact|diagram|custom (?:workshop|app|preview)|games?|simulation|visuali[sz]\w*|mini[- ]?app|budget|gallery|ui|widget)\b",
    re.IGNORECASE,
)


def relevant(prompt, registry):
    config = registry.display
    if config and config.intent != "auto":
        if callable(config.intent):
            return config.intent(prompt) is True
        return config.intent == "always" or prompt.lower().startswith("/ui ")
    return isinstance(prompt, str) and bool(
        simple.requested(prompt)
        or re.search(r"make (it|that) editable", prompt, re.IGNORECASE)
        or INTENT.search(prompt)
        or any(k.lower() in prompt.lower() for k in registry.aliases)
    )


def direct(agent):
    return (
        isinstance(agent, BaseChatModel)
        or isinstance(agent, RunnableBinding)
        and isinstance(agent.bound, BaseChatModel)
    )


def projected_props(allowed):
    fields = {"text", "label", "unit", "value"}
    for types, keys in [
        ({"chart"}, "kind xKey yKey"),
        ({"chart", "table", "timeline", "map", "diagram"}, "data"),
        ({"number", "slider", "loan_calculator"}, "min max step"),
        (
            {"loan_calculator"},
            "principal annual_interest_percent tenure_years currency",
        ),
        ({"form", "button"}, "action"),
        (
            {
                "form",
                "checkbox",
                "select",
                "slider",
                "number",
                "date",
                "document",
                "input",
            },
            "required visible_if",
        ),
        ({"select"}, "options"),
        ({"math", "kpi"}, "expression bind"),
        ({"image", "audio", "pdf", "video"}, "asset"),
    ]:
        if types.intersection(allowed):
            fields.update(keys.split())
    props = Props.model_json_schema()["properties"]
    result = {}
    for key in sorted(fields):
        value = props[key]
        if "anyOf" in value:
            options = [v for v in value["anyOf"] if v.get("type") != "null"]
            value = options[0] if len(options) == 1 else {"anyOf": options}
        result[key] = {k: v for k, v in value.items() if k not in ("default", "title")}
    return {"type": "object", "properties": result, "additionalProperties": False}


def tool(allowed, typed=False):
    hints = [
        "spec: {id,type,props,children?}. Each child has unique id,type,props. Props: label,text,value,unit."
    ]
    hints.append(
        "Call render_ui once. Examples illustrate structure only. Replace all example values with the supplied data."
    )
    if "table" in allowed:
        hints.append(
            'Table arguments: {"spec":{"id":"items","type":"table","props":{"data":[{"code":"X","units":4}]}}}'
        )
    if "form" in allowed:
        hints.append(
            'Form arguments: {"spec":{"id":"review","type":"form","props":{"action":"submit"},"children":[{"id":"name","type":"input","props":{"label":"Name","required":true}}]}}'
        )
    if "chart" in allowed:
        hints.append(
            'Chart arguments: {"spec":{"id":"trend","type":"chart","props":{"kind":"line","xKey":"month","yKey":"units","data":[{"month":"Apr","units":4}]}}}'
        )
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
                            "id": {"type": "string"},
                            "type": {"type": "string", "enum": list(allowed)},
                            "props": projected_props(allowed)
                            if typed
                            else {"type": "object"},
                            "children": {"type": "array", "items": {"type": "object"}},
                        },
                        "required": ["id", "type"],
                    }
                },
                "required": ["spec"],
            },
        },
    }


def select(prompt, allowed, registry):
    """Filter a clear request locally. Ambiguous requests retain the small catalog."""
    if (
        not prompt
        or registry.custom
        or (registry.display and registry.display.intent != "auto")
    ):
        return allowed
    if registry.display and registry.display.tool_schema == "simple":
        requested = simple.requested(prompt)
        if requested:
            if "form" in requested:
                requested.update(("input", "date", "number", "checkbox"))
            return tuple(k for k in allowed if k in requested)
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
    if "form" in kinds or "dashboard" in text:
        kinds.update(
            (
                "form",
                "input",
                "number",
                "slider",
                "checkbox",
                "date",
                "select",
                "button",
                "tabs",
                "column",
                "row",
                "card",
                "grid",
            )
        )
    kinds.update(registry.aliases)
    kinds.update(("text", "heading", "custom_app"))
    return tuple(k for k in allowed if k in kinds)


def definitions(allowed, registry=None):
    declarative = tuple(k for k in allowed if k not in ("motion_app", "custom_app"))
    if registry and registry.display and registry.display.tool_schema == "simple":
        return simple.definition(allowed)
    typed = registry and registry.display and registry.display.tool_schema == "typed"
    tools = [tool(declarative, typed)] if declarative else []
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
    if "custom_app" in allowed:
        tools.append(
            {
                "type": "function",
                "function": {
                    "name": "create_custom_app",
                    "description": "Build a bespoke interactive preview when built-in widgets are insufficient. Supply one complete offline HTML document with inline CSS and JavaScript. SVG and canvas are supported. No remote assets, navigation, credentials, storage or external actions.",
                    "parameters": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "label": {
                                "type": "string",
                                "description": "Short accessible title",
                            },
                            "html": {
                                "type": "string",
                                "description": "Complete responsive HTML under 30000 characters, no Markdown fences. Include initial data and working controls.",
                            },
                        },
                        "required": ["label", "html"],
                    },
                },
            }
        )
    if registry and declarative:
        fn = tools[0]["function"]
        for name, entry in registry.catalog().items():
            definition = fn["parameters"]["properties"]["spec"]["properties"]
            definition["type"]["enum"].append(name)
            if typed:
                definition["props"]["properties"].update(
                    entry["properties"]["properties"]
                )
            fn["description"] += (
                f" {name} v{entry['version']}: {entry['description']}. Example props: {entry['example']}"
            )
    return tools


def get_tools(mode: Literal["off", "components", "full"] | None = None) -> list[dict]:
    """Return fresh LangChain function definitions for a model you own."""
    active = runtime.get()
    if mode is None:
        mode = active.registry.mode if active else "components"
    registry = Registry(mode, {}, {}, None, None)
    if active:
        return (
            definitions(
                active.registry.allowed(active.sandbox and mode == "full"),
                active.registry,
            )
            if mode != "off"
            else []
        )
    return definitions(registry.allowed(mode == "full"))


UI_NAMES = {"render_ui", "create_mini_app", "create_custom_app"}


class RunUI(NamedTuple):
    registry: Registry
    sandbox: bool
    progress: Callable
    debug: bool
    execution: str
    warning_trace: Callable
    stop: RunControl
    record_limit: Callable


runtime: ContextVar[RunUI | None] = ContextVar("arvadio_ui_runtime", default=None)


def retry_allowed(model, registry):
    """Only explicit, display-only retries. Never drop a developer tool or choice."""
    if not registry.display or not registry.display.retry_without_ui:
        return False
    if isinstance(model, RunnableBinding):
        if any(
            k in model.kwargs
            for k in (
                "tool_choice",
                "parallel_tool_calls",
                "functions",
                "function_call",
            )
        ):
            return False
        return all(
            isinstance(t, dict) and t.get("function", {}).get("name") in UI_NAMES
            for t in model.kwargs.get("tools", []) or []
        )
    return True


def prebound(model):
    return isinstance(model, RunnableBinding) and any(
        isinstance(t, dict) and t.get("function", {}).get("name") in UI_NAMES
        for t in model.kwargs.get("tools", []) or []
    )


def text_model(model):
    if not prebound(model):
        return model
    business = [
        t
        for t in model.kwargs["tools"]
        if not (isinstance(t, dict) and t.get("function", {}).get("name") in UI_NAMES)
    ]
    if business:
        opts = dict(model.kwargs, tools=business)
        choice = opts.get("tool_choice")
        if (isinstance(choice, str) and choice in UI_NAMES) or (
            isinstance(choice, dict)
            and choice.get("function", {}).get("name") in UI_NAMES
        ):
            opts.pop("tool_choice", None)
        return model.model_copy(update={"kwargs": opts})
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


def without_display_calls(reply):
    # ToolNode dispatches every normalized call. Keep the original business IDs
    # and provider reasoning blocks but never forward a display as an action.
    def actions(calls):
        return [c for c in calls if c.get("name") not in UI_NAMES]

    extra = dict(reply.additional_kwargs)
    extra.pop("tool_calls", None)
    content = reply.content
    if isinstance(content, list):
        content = [
            block
            for block in content
            if not (
                isinstance(block, dict)
                and block.get("type") in {"tool_use", "tool_call", "function_call"}
                and block.get("name") in UI_NAMES
            )
        ]
    return reply.model_copy(
        update={
            "tool_calls": actions(reply.tool_calls),
            "invalid_tool_calls": actions(reply.invalid_tool_calls),
            "content": content,
            "additional_kwargs": extra,
            "response_metadata": {**reply.response_metadata, "arvadio_ui": []},
        }
    )


def business_turn(reply):
    if active := runtime.get():
        active.progress(
            "UI01 · Display skipped while your graph handles a business tool. Request the display after the tool result.",
            "warning",
        )
    return without_display_calls(reply)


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

    from ..feedback import diagnostics, failure

    reason = type(exc).__name__
    detail = failure(exc)
    reason += " " + detail.summary()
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
    elif (
        isinstance(exc, DisplayIssue)
        or isinstance(exc, ValueError)
        and str(exc)
        in {
            "Unsupported component",
            "Bad series",
            "Malformed arguments",
            "Invalid tool",
            "Use a single root",
            "Invalid price range",
            "Invalid identifiers",
            "Application verification failed",
            "Application rejected display data",
        }
    ):
        reason += " " + str(exc)
    active = runtime.get()
    prefix = f"Run {active.execution[:10]} · " if active else ""
    note = f"UI01 · {prefix}UI fallback · {reason.strip()} · Check display tool arguments. Open https://arvadio.github.io/errors/#ui01"
    if active:
        active.progress(note, "warning")
        if active.debug:
            active.warning_trace(reason.strip() + "\n" + diagnostics(exc), exc)
    log.warning(
        "%s%s", note, "\n" + diagnostics(exc) if active and active.debug else ""
    )


def rejected(exc):
    from ..feedback import failure

    return failure(exc).rejected


def invoke_ui(
    model,
    messages,
    *,
    mode: Literal["off", "components", "full"] | None = None,
    config=None,
) -> AIMessage:
    """Call one unbound chat model in a graph node. Preserve developer messages exactly."""
    if mode is None:
        mode = active.registry.mode if (active := runtime.get()) else "components"
    if mode not in ("off", "components", "full"):
        raise ValueError("Choose off, components or full.")
    active = runtime.get()
    registry, sandbox = (
        (active.registry, active.sandbox)
        if active
        else (Registry(mode, {}, {}, None, None), mode == "full")
    )
    if mode == "off" or registry.mode == "off":
        if active and active.debug:
            log.warning(
                "Run %s · display tools disabled for this turn", active.execution[:10]
            )
        return model.invoke(messages, config=config)
    if not isinstance(messages, str):
        messages = (
            messages.to_messages()
            if hasattr(messages, "to_messages")
            else convert_to_messages(messages)
        )
    prompt = (
        messages
        if isinstance(messages, str)
        else next(
            (
                message.text
                for message in reversed(messages)
                if isinstance(message, HumanMessage)
            ),
            None,
        )
    )
    if not prebound(model) and prompt and not relevant(prompt, registry):
        return model.invoke(messages, config=config)
    prepared = prepare(
        model,
        messages,
        registry,
        sandbox and mode == "full",
        prompt
        if registry.display and registry.display.tool_schema == "simple"
        else None,
    )
    if not prepared:
        return model.invoke(messages, config=config)
    bound, enhanced, allowed = prepared
    from langchain_core.callbacks import BaseCallbackHandler
    from langchain_core.runnables.config import merge_configs

    class PartialText(BaseCallbackHandler):
        def on_llm_new_token(self, token, *, chunk=None, **kwargs):
            message = getattr(chunk, "message", None)
            if message is not None and message.text:
                pieces.append(str(message.text))

    pieces = []
    try:
        reply = bound.invoke(
            enhanced, config=merge_configs(config or {}, {"callbacks": [PartialText()]})
        )
    except Exception as exc:
        if not rejected(exc):
            raise
        report(exc)
        if pieces or (active and active.stop.drain_requested):
            return AIMessage(
                content="".join(pieces), response_metadata={"arvadio_ui": []}
            )
        if not retry_allowed(model, registry):
            raise
    else:
        if active and active.debug:
            log.warning(
                "Run %s · graph model returned %d display calls and %d invalid calls",
                active.execution[:10],
                sum(c["name"] in UI_NAMES for c in reply.tool_calls),
                len(reply.invalid_tool_calls),
            )
        if not ui_call(reply) and not reply.invalid_tool_calls:
            return reply.model_copy(
                update={
                    "response_metadata": {**reply.response_metadata, "arvadio_ui": []}
                }
            )
        if any(
            c["name"] not in UI_NAMES
            for c in [*reply.tool_calls, *reply.invalid_tool_calls]
        ):
            return business_turn(reply) if ui_call(reply) else reply
        try:
            if reply.invalid_tool_calls:
                raise ValueError("Malformed arguments")
            item = surface(reply, registry, allowed, "preview", 0)
        except (ValueError, TypeError, KeyError, RecursionError, AttributeError) as exc:
            report(exc)
            item = None
        if item or reply.text:
            # Persist normalized specs separately from provider tool-call history.
            calls = []
            if item:
                call = reply.tool_calls[0]
                if call["name"] == "render_ui":
                    call = {**call, "args": {"spec": item["spec"]}}
                calls.append(call)
            cleaned = without_display_calls(reply)
            metadata = {**reply.response_metadata, "arvadio_ui": calls}
            if item and "component" in item:
                metadata["arvadio_component"] = item["component"]
            return cleaned.model_copy(update={"response_metadata": metadata})
    if active and active.stop.drain_requested:
        return AIMessage(content="", response_metadata={"arvadio_ui": []})
    if not retry_allowed(model, registry):
        raise DisplayIssue(
            "Display validation failed without text. Inspect UI01 or return a text response."
        )
    answer = text_model(model).invoke(messages, config=config)
    return answer.model_copy(
        update={"response_metadata": {**answer.response_metadata, "arvadio_ui": []}}
    )


def skipped(reason):
    active = runtime.get()
    if active and active.debug:
        log.info("Run %s · display skipped · %s", active.execution[:10], reason)
        active.warning_trace(reason)


def get_tools_for_catalog():
    reg = Registry("full", {}, {}, None, None)
    return definitions(reg.allowed(True), reg) + definitions(
        Registry("components", {}, {}, None, None).allowed()
    )


def prepare(model, data, registry, isolated=False, prompt=None):
    allowed = select(prompt, registry.allowed(isolated), registry)
    if not allowed:
        return skipped("No authorized display types")
    kwargs = {}
    wrapper_model = model
    wrapper = None
    if isinstance(model, RunnableBinding):
        kwargs = dict(model.kwargs)
        if model.config or model.config_factories:
            wrapper = model
        model = model.bound
    existing = kwargs.pop("tools", [])
    if not isinstance(existing, list):
        return skipped("Provider tools are not a list")
    reserved = [
        t
        for t in existing
        if isinstance(t, dict)
        and (t.get("function", {}).get("name") or t.get("name")) in UI_NAMES
    ]
    if reserved:
        known = [
            *get_tools_for_catalog(),
            *definitions(registry.allowed(isolated), registry),
        ]
        if any(t not in known for t in reserved):
            raise ValueError(
                "Reserved Arvadio tool name conflict. Rename the business tool or disable generative UI."
            )
        # Explicitly bound definitions belong to the developer. Do not replace them.
        return wrapper_model, data, registry.allowed(isolated)
    if isinstance(data, str):
        messages = [HumanMessage(content=data)]
    elif isinstance(data, list) and all(isinstance(m, BaseMessage) for m in data):
        messages = data.copy()
    elif hasattr(data, "to_messages"):
        messages = data.to_messages()
    else:
        return skipped("Unsupported message shape")
    tools = definitions(allowed, registry)
    if not tools:
        return skipped("No tools match this catalog")
    try:
        bound = model.bind_tools([*existing, *tools], **kwargs)
        if wrapper is not None:
            # bind_tools already consumed the provider kwargs. Retain the outer
            # runnable's config merge and factories without applying kwargs twice.
            bound = wrapper.model_copy(update={"bound": bound, "kwargs": {}})
    except (TypeError, NotImplementedError, ValueError) as exc:
        report(exc)
        return
    active = runtime.get()
    if active and active.debug:
        log.warning(
            "Run %s · display tools bound · mode=%s · model=%s · types=%d",
            active.execution[:10],
            registry.mode,
            type(model).__name__,
            len(allowed),
        )
    return bound, messages, allowed


def validated(raw, registry, allowed, single):
    import json
    from copy import deepcopy

    if (
        registry.display
        and len(json.dumps(raw, allow_nan=False).encode()) > registry.display.max_bytes
    ):
        raise ValueError("Display exceeds configured byte limit")
    try:
        return registry.parse(raw, allowed)
    except ValueError as error:
        if (
            not single
            or not registry.display
            or not registry.display.repair
            or raw.get("schema_version") != "1.0"
            or raw.get("type") not in allowed
            or raw.get("type") in ("custom_app", "motion_app")
        ):
            raise
        from ..feedback import diagnostics

        try:
            fixed = registry.display.repair(
                deepcopy(raw),
                str(error) if isinstance(error, DisplayIssue) else diagnostics(error),
            )
            if not isinstance(fixed, dict):
                raise TypeError("Expected a component")
            registry.parse(fixed, allowed)
        except Exception:  # noqa: BLE001 - preserve original validation failure
            raise error from None

        # Permit only changes to presentation keys. Never replace records, field
        # values, actions, identity, metadata or authorization references.
        def protected(node):
            return {
                **node,
                "props": {
                    k: v
                    for k, v in node.get("props", {}).items()
                    if node.get("type") != "chart" or k not in ("xKey", "yKey", "kind")
                },
                "children": [protected(c) for c in node.get("children", [])],
            }

        if (
            json.dumps(protected(raw), sort_keys=True)
            != json.dumps(protected(fixed), sort_keys=True)
            or len(json.dumps(fixed, allow_nan=False).encode())
            > registry.display.max_bytes
        ):
            raise ValueError("Repair changed protected data")
        result = registry.parse(fixed, allowed)
        if active := runtime.get():
            active.progress(
                "UI01 · Recovered with one display-only correction. Original data retained.",
                "warning",
            )
        return result


class DisplayVerificationError(ValueError):
    """Application checks could not confirm this view against trusted data."""


def surface(message, registry, allowed, execution, index):
    calls = [c for c in message.tool_calls if c["name"] in UI_NAMES]
    if not calls:
        return
    from ..adapters import reached_limit

    if reached_limit(message):
        record_limit(message)
        raise DisplayIssue(
            "Model output limit reached. Preview withheld. Request a smaller display or increase the provider output limit."
        )
    if len(calls) != 1:
        raise ValueError("Use a single root")
    args = calls[0]["args"]
    corrected = False
    if calls[0]["name"] == "create_custom_app":
        if set(args) != {"label", "html"}:
            raise ValueError("Expected label and html")
        raw = {
            "schema_version": "1.0",
            "id": "preview",
            "type": "custom_app",
            "props": args,
        }
    elif calls[0]["name"] == "create_mini_app":
        raw = {
            "schema_version": "1.0",
            "id": "motion",
            "type": "motion_app",
            "props": {
                "label": args["label"],
                "source": {k: v for k, v in args.items() if k != "label"},
            },
        }
    elif (
        registry.display
        and registry.display.tool_schema == "simple"
        and "spec" not in args
    ):
        try:
            raw = simple.Presentation.model_validate(args).spec()
        except ValueError:
            hints = {"xKey", "yKey", "kind"}
            if not (
                registry.display.drop_table_chart_hints
                and len(message.tool_calls) == 1
                and not message.invalid_tool_calls
                and args.get("type") == "table"
                and "table" in allowed
                and hints.intersection(args)
                and all(
                    isinstance(args[k], str) and len(args[k]) <= 64
                    for k in hints.intersection(args)
                )
            ):
                raise
            clean = {k: v for k, v in args.items() if k not in hints}
            raw = simple.Presentation.model_validate(clean).spec()
            corrected = True
    else:
        if not isinstance(args["spec"], dict):
            raise ValueError("Malformed arguments")
        raw = dict(args["spec"])
        raw.setdefault("schema_version", "1.0")
        if raw.get("type") in ("motion_app", "custom_app"):
            raise ValueError("Invalid tool")
    component = message.response_metadata.get("arvadio_component")
    if (
        registry.custom
        and isinstance(raw.get("type"), str)
        and raw["type"] in registry.catalog()
    ):
        if raw.get("schema_version") != "1.0" or raw.get("children"):
            raise ValueError("Invalid custom component envelope")
        component = {
            "name": raw["type"],
            "version": registry.catalog()[raw["type"]]["version"],
        }
        raw = registry.custom.compose(
            raw["type"],
            raw.get("props", {}),
            registry.catalog()[raw["type"]]["version"],
        )
    registry.check_component(component)
    tree, _ = validated(
        raw,
        registry,
        allowed,
        len(message.tool_calls) == 1 and not message.invalid_tool_calls,
    )
    spec = tree.model_dump(mode="json", exclude_none=True, exclude_unset=True)
    if registry.display and (verify := registry.display.verify_display) is not None:
        from copy import deepcopy
        from inspect import iscoroutine

        try:
            decision = verify(deepcopy(spec))
            if iscoroutine(decision):
                decision.close()
        except Exception:  # noqa: BLE001 - never include application data in diagnostics
            raise DisplayVerificationError("Application verification failed") from None
        if decision is not True:
            raise DisplayVerificationError("Application rejected display data")
    if corrected and (active := runtime.get()):
        active.progress(
            "UI01 · Removed chart settings from a table. Original rows retained.",
            "warning",
        )
    return {
        "spec": spec,
        **({"component": component} if component else {}),
        "message_id": "m" + execution,
        "index": index,
        "revision": 0,
        "state": {},
        "types": {
            n.id: registry.aliases.get(n.type, {}).get("renderer", n.type)
            for n in walk(tree)
        },
    }


def record_limit(chunk):
    from ..adapters import reached_limit

    active = runtime.get()
    if active and reached_limit(chunk):
        active.record_limit()


def stream(prepared, config, registry, execution, index, results, stop, fallback=None):
    bound, messages, allowed = prepared
    response = None
    try:
        for chunk in bound.stream(messages, config):
            if stop.drain_requested:
                return
            response = chunk if response is None else response + chunk
            record_limit(chunk)
            if chunk.text:
                yield str(chunk.text)
    except Exception as exc:
        if not rejected(exc):
            raise
        report(exc)
        if not (response and response.text) and not (
            fallback and retry_allowed(fallback[0], registry)
        ):
            raise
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
        if not retry_allowed(model, registry):
            raise DisplayIssue(
                "Display validation failed without text. Inspect UI01 or return a text response."
            )
        for chunk in text_model(model).stream(original, config):
            if stop.drain_requested:
                return
            record_limit(chunk)
            if chunk.text:
                yield str(chunk.text)


def ui(model):
    """Wrap a LangChain model once. Use normal invoke/ainvoke and inherit serve's mode."""
    from langchain_core.runnables import RunnableLambda

    def respond(messages, config):
        return invoke_ui(model, messages, config=config)

    return RunnableLambda(respond)
