"""The application framework for AI workflows."""

from asyncio import AbstractEventLoop
from collections.abc import Callable
from os import PathLike
from pathlib import Path
from typing import Any

__version__ = "0.4.1"
__all__ = ["__version__", "serve"]


def serve(
    agent: Any,
    *,
    title: str = "Claris",
    db: Any = None,
    suggestions: list[str] | None = None,
    description: str | None = None,
    stream: bool = True,
    stream_nodes: list[str] | None = None,
    threads: bool = True,
    title_model: Any = None,
    agent_names: dict[str, str] | None = None,
    show_tool_details: bool = False,
    redact: Callable[[str], str] | None = None,
    storage: str | PathLike | None = None,
    debug: bool = False,
    max_chars: int = 16000,
    max_active: int = 3,
    requests_per_minute: int = 30,
    allow_regenerate: bool = False,
    async_loop: AbstractEventLoop | None = None,
    max_workers: int = 32,
    input_mapper: Callable[[str], dict] | None = None,
    history_mapper: Callable[[dict], list[tuple[str, str]]] | None = None,
) -> None:
    """Render one chat application from a Streamlit entry script."""
    from langchain_core.runnables import Runnable, RunnableLambda

    if db is not None:
        from .migration import validate_db

        validate_db(agent, db)
        if storage and str(storage).endswith(".json"):
            raise ValueError("Use a SQLite metadata index with db.")
    if suggestions is not None and (
        not isinstance(suggestions, list)
        or len(suggestions) > 4
        or not all(
            isinstance(x, str) and x.strip() and len(x) <= 120 for x in suggestions
        )
    ):
        raise ValueError("Provide up to four short prompt suggestions.")
    if stream_nodes is not None and (
        not isinstance(stream_nodes, list)
        or not stream_nodes
        or not all(isinstance(n, str) and n.strip() for n in stream_nodes)
    ):
        raise ValueError("Provide a list of streaming node names.")
    if not isinstance(agent, Runnable):
        if not callable(agent):
            raise TypeError(
                "Expected a compiled LangGraph graph, Runnable or callable."
            )
        agent = RunnableLambda(agent)
    if (
        not isinstance(title, str)
        or not title.strip()
        or (description is not None and not isinstance(description, str))
    ):
        raise ValueError("Provide a nonempty title and optional text description.")
    if any(
        type(x) != bool
        for x in (stream, threads, debug, show_tool_details, allow_regenerate)
    ):
        raise TypeError("Chat switches must be boolean.")
    if any(
        type(x) != int or x < 1
        for x in (max_chars, max_active, requests_per_minute, max_workers)
    ):
        raise ValueError("Limits must be positive integers.")
    if title_model is not None and (
        title_model is agent or not callable(getattr(title_model, "invoke", None))
    ):
        raise ValueError("Use a separate title model with invoke().")
    if agent_names is not None and (
        not isinstance(agent_names, dict)
        or not all(
            isinstance(x, str) and x.strip() and len(x) <= 100
            for p in agent_names.items()
            for x in p
        )
    ):
        raise ValueError("agent_names must map node names to short labels.")
    if (show_tool_details or redact is not None) and not callable(redact):
        raise ValueError("Provide redact(text) before enabling tool details.")
    if storage is not None and (
        not isinstance(storage, (str, PathLike))
        or not str(storage).strip()
        or "\x00" in str(storage)
        or Path(storage).is_dir()
    ):
        raise ValueError("storage must be a SQLite or JSON file path.")
    from langgraph.pregel import Pregel

    if input_mapper is not None or history_mapper is not None:
        if not isinstance(agent, Pregel) or any(
            fn is not None and not callable(fn) for fn in (input_mapper, history_mapper)
        ):
            raise ValueError(
                "Custom state adapters require a graph and callable mappers."
            )
        if allow_regenerate:
            raise ValueError("Graph regeneration requires standard message state.")
    if allow_regenerate and isinstance(agent, Pregel) and not agent.checkpointer:
        raise ValueError("Graph regeneration requires a checkpointer.")
    if async_loop is not None and (
        not isinstance(async_loop, AbstractEventLoop)
        or not async_loop.is_running()
        or not isinstance(agent, Pregel)
    ):
        raise ValueError(
            "Supply a running background event loop with a compiled graph."
        )
    import streamlit as st

    if not st.runtime.exists():
        print(
            "Start this app with claris run ui.py (replace ui.py with your filename)."
        )
        return
    from .ui import render

    render(
        agent,
        title,
        description,
        threads,
        storage,
        db is not None,
        suggestions,
        {
            "stream": stream,
            "stream_nodes": stream_nodes,
            "names": agent_names,
            "details": show_tool_details,
            "redact": redact,
            "title_model": title_model,
            "debug": debug,
            "max_chars": max_chars,
            "limit": max_active,
            "rate": requests_per_minute,
            "allow_regenerate": allow_regenerate,
            "async_loop": async_loop,
            "max_workers": max_workers,
            "input_mapper": input_mapper,
            "history_mapper": history_mapper,
        },
    )
