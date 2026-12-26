"""Isolate streaming and event-loop lifetimes from the UI."""

import asyncio
from collections.abc import Iterator

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver


def sync_iter(source) -> Iterator:
    """Consume an async iterator on one worker-owned loop."""
    with asyncio.Runner() as runner:
        try:
            while True:
                try:
                    item = runner.run(anext(source))
                except StopAsyncIteration:
                    return
                yield item
        finally:
            if hasattr(source, "aclose"):
                runner.run(source.aclose())


def graph_stream(graph, data, config, control, loop=None, context=None):
    options = {
        "stream_mode": ["messages", "custom", "values"],
        "subgraphs": True,
        "version": "v2",
        "control": control,
    }
    if context is not None:
        options["context"] = context
    if loop is not None:
        yield from loop_stream(loop, graph.astream(data, config, **options))
    elif not graph.checkpointer or isinstance(graph.checkpointer, InMemorySaver):
        yield from sync_iter(graph.astream(data, config, **options))
    else:
        yield from graph.stream(data, config, **options)


def runnable_stream(agent, data, config, output_mapper):
    """Map completed structured results once. Stream native text incrementally."""
    from langchain_core.runnables import RunnableLambda

    synchronous = (
        isinstance(agent, RunnableLambda) and getattr(agent, "afunc", None) is None
    )
    if output_mapper is not None:
        result = (
            agent.invoke(data, config)
            if synchronous
            else asyncio.run(agent.ainvoke(data, config))
        )
        text = output_mapper(result)
        if not isinstance(text, str):
            raise TypeError("output_mapper must return a string.")
        yield text
    elif synchronous:
        yield from agent.stream(data, config)
    else:
        yield from sync_iter(agent.astream(data, config))


def visible(value) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, (HumanMessage, AIMessage)):
        if isinstance(value, AIMessage) and (
            value.tool_calls or value.invalid_tool_calls
        ):
            from ._ui.model import ui_call

            if ui_call(value):
                if value.text:
                    return str(value.text)
                if value.invalid_tool_calls:
                    return "The model returned invalid tool arguments without a text answer."
                return "Interactive result"
            return ""
        text = (
            visible(value.content)
            if isinstance(value.content, list)
            else str(value.text)
        )
        # A display label belongs in the view, never in the next model request.
        if (
            isinstance(value, AIMessage)
            and not text
            and value.response_metadata.get("arvadio_ui")
        ):
            return "Interactive result"
        return text
    if isinstance(value, list):
        return "".join(
            block if isinstance(block, str) else block["text"]
            for block in value
            if isinstance(block, str)
            or (
                isinstance(block, dict)
                and block.get("type") in ("text", "output_text")
                and isinstance(block.get("text"), str)
            )
        )
    if isinstance(value, dict):
        for key in ("output", "answer", "response", "content", "result"):
            if key in value:
                return visible(value[key])
        if value.get("messages"):
            return visible(value["messages"][-1])
    return ""


def transcript(values) -> list[list[str]]:
    return [
        ["user" if isinstance(m, HumanMessage) else "assistant", visible(m)]
        for m in values.get("messages", [])
        if isinstance(m, (AIMessage, HumanMessage)) and visible(m)
    ]


def on_loop(loop, coroutine):
    """Run on the application's persistent async resource loop."""
    if not loop.is_running():
        coroutine.close()
        raise RuntimeError("The graph event loop is no longer running")
    return asyncio.run_coroutine_threadsafe(coroutine, loop).result()


def loop_stream(loop, source):
    async def next_item():
        return await anext(source)

    try:
        while True:
            try:
                yield on_loop(loop, next_item())
            except StopAsyncIteration:
                return
    finally:

        async def close():
            await source.aclose()

        on_loop(loop, close())


def reached_limit(message):
    """Recognize provider stop metadata without guessing from punctuation."""
    metadata = getattr(message, "response_metadata", {}) or {}
    for key in ("finish_reason", "stop_reason", "finishReason"):
        if str(metadata.get(key, "")).lower() in {
            "max_tokens",
            "max_output_tokens",
            "length",
            "max_length",
        }:
            return True
    details = metadata.get("incomplete_details")
    return isinstance(details, dict) and details.get("reason") == "max_output_tokens"
