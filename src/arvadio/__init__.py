"""Build beyond the prototype."""

from asyncio import AbstractEventLoop
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from io import BytesIO
from os import PathLike
from pathlib import Path
from typing import Any, Literal

from ._ui.model import get_tools, invoke_ui, ui
from .display import ComponentRegistry, Display, Playground
from .policy import Principal, Production, current_principal, oidc_identity


class ConfigurationError(TypeError, ValueError):
    """Invalid grouped app options. Compatible with both historical error types."""


@dataclass(frozen=True, slots=True)
class UploadedFile:
    name: str
    content_type: str
    data: bytes

    def open(self) -> BytesIO:
        """Create an independent seekable stream for a parser."""
        return BytesIO(self.data)


__version__ = "0.12.0.dev0"
tools = get_tools()
__all__ = [
    "ComponentRegistry",
    "Display",
    "Playground",
    "Principal",
    "Production",
    "UploadedFile",
    "__version__",
    "create_app",
    "current_principal",
    "get_tools",
    "invoke_ui",
    "oidc_identity",
    "serve",
    "tools",
    "ui",
]


def create_app(
    agent: Any,
    *,
    generative_ui: Literal["off", "components", "full"] | Display = "off",
    theme: Literal["dark", "light", "system"] = "dark",
    ui_model: Any = None,
    components: dict[str, dict[str, str]] | ComponentRegistry | None = None,
    assets: dict[str, str] | None = None,
    font: Literal["system", "inter", "serif", "mono"] = "inter",
    custom_css: str | None = None,
    adapter: Callable[[Any], Any]
    | Literal[
        "crewai",
        "autogen",
        "pydantic_ai",
        "pydantic_ai_stream",
        "llama_index",
        "llama_index_stream",
        "openai_agents_stream",
        "openai_agents",
    ]
    | None = None,
    production: Production | None = None,
    brand: str = "Arvadio",
    logo: str = "./logo.png",
    title: str = "Arvadio",
    playground: Playground | None = None,
    db: Any = None,
    history: str = "auto",
    thread_ids: Callable[[], Iterable[str]] | None = None,
    accent: str = "#af92ff",
    placeholder: str = "Ask anything",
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
    file_mapper: Callable[[str, tuple[UploadedFile, ...]], Any] | None = None,
    input_mapper: Callable[[str], Any] | None = None,
    output_mapper: Callable[[Any], str] | None = None,
    context: Any = None,
    history_mapper: Callable[[Any], list[tuple[str, str]]] | None = None,
):
    """Build an ASGI app around a compiled graph or runnable."""
    import re
    from copy import deepcopy
    from inspect import signature

    from langchain_core.runnables import Runnable, RunnableLambda

    from ._ui.capabilities import Registry

    given = locals().copy()
    problems = []
    for name in (
        "stream",
        "threads",
        "debug",
        "show_tool_details",
        "allow_regenerate",
        "max_chars",
        "max_active",
        "requests_per_minute",
        "max_workers",
        "input_mapper",
        "output_mapper",
        "history_mapper",
        "file_mapper",
    ):
        value = given[name]
        default = signature(create_app).parameters[name].default
        if type(default) is bool:
            valid = type(value) is bool
            expected = "True or False"
        elif type(default) is int:
            valid = type(value) is int and value > 0
            expected = "a positive integer"
        else:
            valid = value is None or callable(value)
            expected = "a callable or None"
        if not valid:
            problems.append(
                f"{name} expects {expected}, received {type(value).__name__}. Try {name}={default!r} (default)."
            )
    if problems:
        raise ConfigurationError("CFG01 · " + " ".join(problems))
    if history == "browser" and db is not None:
        raise ValueError(
            "history='browser' conflicts with db. Remove db for private browser histories or use history='local' on loopback."
        )
    if playground is not None and not isinstance(playground, Playground):
        raise TypeError("playground expects arvadio.Playground().")
    display = (
        generative_ui
        if isinstance(generative_ui, Display)
        else Display(mode=generative_ui)
        if generative_ui in ("off", "components", "full")
        else None
    )
    if display is None:
        raise ValueError('Set generative_ui to "off", "components" or "full".')
    generative_ui = display.mode
    custom = deepcopy(components) if isinstance(components, ComponentRegistry) else None
    if custom is not None:
        components = None
    if theme not in ("dark", "light", "system") or font not in (
        "system",
        "inter",
        "serif",
        "mono",
    ):
        raise ValueError(
            "Use theme dark, light or system and font inter, system, serif or mono."
        )
    if custom_css is not None and (
        not isinstance(custom_css, str) or len(custom_css) > 32768
    ):
        raise ValueError("Use up to 32 KiB of trusted CSS.")
    if isinstance(adapter, str):
        from ._external import adapt

        agent = adapt(agent, adapter)
    elif adapter is not None:
        if not callable(adapter):
            raise TypeError("adapter must return a runnable, graph or callable.")
        agent = adapter(agent)
    if any(
        v is not None and (not isinstance(v, dict) or len(v) > 32)
        for v in (components, assets)
    ):
        raise ValueError("Provide a dictionary of at most 32 components or assets.")
    registry = Registry(
        generative_ui,
        deepcopy(components or {}),
        deepcopy(assets or {}),
        production,
        ui_model,
        display.model_copy(
            update={
                "include": deepcopy(display.include),
                "exclude": display.exclude.copy(),
            }
        ),
        custom,
        playground or Playground(),
    )
    if generative_ui != "off" and storage and str(storage).endswith(".json"):
        raise ValueError(
            "Interactive responses require SQLite metadata. Choose a .sqlite path."
        )
    if history not in ("auto", "browser", "local"):
        raise ValueError(
            "Choose history='local' for your own private database or 'browser' for separate profiles."
        )
    if not isinstance(accent, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
        raise ValueError("Use a six-digit color such as #af92ff.")
    if not isinstance(placeholder, str) or not placeholder.strip():
        raise ValueError("Provide a message placeholder.")
    if history == "local" and db is None:
        db = "auto"
    if thread_ids is not None and (db is None or not callable(thread_ids)):
        raise ValueError("Provide a thread_ids function with db or local history.")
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
                f"Expected a compiled LangGraph graph, Runnable or callable. Received {type(agent).__name__}. Try arvadio.serve(agent) with the compiled object."
            )
        agent = RunnableLambda(agent)
    if (
        not isinstance(title, str)
        or not title.strip()
        or (description is not None and not isinstance(description, str))
    ):
        raise ValueError("Provide a nonempty title and optional text description.")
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
    distributed = isinstance(storage, str) and storage.startswith(
        ("postgresql://", "postgres://")
    )
    if distributed and (
        not isinstance(production, Production)
        or production.resolve is None
        or file_mapper
        or allow_regenerate
    ):
        raise ValueError(
            "PostgreSQL requires Production with a resolve(tenant, subject) identity lookup. Disable uploads and regeneration for queued runs."
        )
    if (
        production
        and isinstance(production, Production)
        and not distributed
        and (production.worker_mode != "both" or production.max_attempts != 1)
    ):
        raise ValueError(
            "Distributed workers and automatic retries require PostgreSQL."
        )
    if (
        storage is not None
        and not distributed
        and (
            not isinstance(storage, (str, PathLike))
            or not str(storage).strip()
            or "\x00" in str(storage)
            or Path(storage).is_dir()
        )
    ):
        raise ValueError("storage must be a SQLite or JSON file path.")
    from langgraph.pregel import Pregel

    is_graph = isinstance(agent, Pregel)
    if stream_nodes and not is_graph:
        import warnings

        warnings.warn(
            "stream_nodes only filters compiled graph output. Remove it for this adapter.",
            UserWarning,
            stacklevel=2,
        )
    if (
        distributed
        and is_graph
        and (
            production.max_attempts > 1
            or "sqlite" in type(agent.checkpointer).__module__
        )
    ):
        raise ValueError(
            "Use a shared durable graph checkpointer and max_attempts=1. Reconcile graph interruptions explicitly."
        )
    if any(
        fn is not None and not callable(fn)
        for fn in (input_mapper, output_mapper, history_mapper)
    ):
        raise ValueError("Provide callable input, output and history mappers.")
    if file_mapper is not None and (not callable(file_mapper) or allow_regenerate):
        raise ValueError(
            "Provide a callable file_mapper and disable regeneration for uploads."
        )
    if not is_graph and (history_mapper is not None or context is not None):
        raise ValueError("Use history_mapper and context with compiled graphs only.")
    if is_graph and output_mapper is not None:
        raise ValueError(
            "Use history_mapper to select public messages from graph state."
        )
    if (
        is_graph
        and allow_regenerate
        and (input_mapper is not None or history_mapper is not None)
    ):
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
    if (
        not isinstance(brand, str)
        or not brand.strip()
        or not isinstance(logo, str)
        or not re.fullmatch(r"(?:\./|/)[a-zA-Z0-9_/-]+\.(?:svg|png|webp|jpg)", logo)
        or logo.startswith("//")
    ):
        raise ValueError("Use a brand name and a local logo path.")
    if production is not None:
        from langgraph.checkpoint.memory import InMemorySaver

        if (
            not isinstance(production, Production)
            or db is not None
            or debug
            or not storage
            or str(storage).endswith(".json")
            or str(storage) == ":memory:"
        ):
            raise ValueError(
                "Production requires a Production policy and persistent SQLite or PostgreSQL storage. Disable personal imports and debug mode."
            )
        if is_graph and (
            not agent.checkpointer or isinstance(agent.checkpointer, InMemorySaver)
        ):
            raise ValueError("Production graphs require a durable checkpointer.")
        if file_mapper and production.scan is None:
            raise ValueError("Production document handling requires a scan hook.")
    if generative_ui != "off":
        import warnings

        from ._ui.model import direct

        if not direct(agent) and not is_graph and ui_model is None:
            warnings.warn(
                "This agent controls its own model calls. Return an AIMessage with Arvadio UI tools or keep text responses. See https://arvadio.github.io/interactive/",
                UserWarning,
                stacklevel=2,
            )
    from .server import application

    return application(
        agent,
        production,
        brand,
        logo,
        title,
        description,
        threads,
        storage,
        db is not None,
        history,
        thread_ids,
        accent,
        placeholder,
        suggestions,
        registry,
        theme,
        font,
        custom_css,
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
            "file_mapper": file_mapper,
            "input_mapper": input_mapper,
            "output_mapper": output_mapper,
            "context": context,
            "history_mapper": history_mapper,
        },
    )


def serve(
    agent: Any,
    *,
    generative_ui: Literal["off", "components", "full"] | Display = "off",
    theme: Literal["dark", "light", "system"] = "dark",
    ui_model: Any = None,
    components: dict[str, dict[str, str]] | ComponentRegistry | None = None,
    assets: dict[str, str] | None = None,
    font: Literal["system", "inter", "serif", "mono"] = "inter",
    custom_css: str | None = None,
    adapter: Callable[[Any], Any]
    | Literal[
        "crewai",
        "autogen",
        "pydantic_ai",
        "pydantic_ai_stream",
        "llama_index",
        "llama_index_stream",
        "openai_agents_stream",
        "openai_agents",
    ]
    | None = None,
    asgi: bool = False,
    production: Production | None = None,
    title: str = "Arvadio",
    host: str | None = None,
    port: int | None = None,
    open_browser: bool | None = None,
    brand: str = "Arvadio",
    logo: str = "./logo.png",
    share: bool | None = None,
    playground: Playground | None = None,
    db: Any = None,
    history: str = "auto",
    thread_ids: Callable[[], Iterable[str]] | None = None,
    accent: str = "#af92ff",
    placeholder: str = "Ask anything",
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
    file_mapper: Callable[[str, tuple[UploadedFile, ...]], Any] | None = None,
    input_mapper: Callable[[str], Any] | None = None,
    output_mapper: Callable[[Any], str] | None = None,
    context: Any = None,
    history_mapper: Callable[[Any], list[tuple[str, str]]] | None = None,
) -> Any:
    """Serve a function, runnable or graph with the bundled chat client.

    generative_ui defaults to off. Use components with a tool-capable chat
    model or full for user-run custom apps and motion previews on compatible clients.
    ui_model optionally adds a model call for opaque agents. See create_app
    for history, storage, workflow and branding options."""
    from .cli import start

    options = {
        "title": title,
        "brand": brand,
        "logo": logo,
        "theme": theme,
        "generative_ui": generative_ui,
        "ui_model": ui_model,
        "components": components,
        "assets": assets,
        "font": font,
        "custom_css": custom_css,
        "adapter": adapter,
        "production": production,
        "playground": playground,
        "db": db,
        "history": history,
        "thread_ids": thread_ids,
        "accent": accent,
        "placeholder": placeholder,
        "suggestions": suggestions,
        "description": description,
        "stream": stream,
        "stream_nodes": stream_nodes,
        "threads": threads,
        "title_model": title_model,
        "agent_names": agent_names,
        "show_tool_details": show_tool_details,
        "redact": redact,
        "storage": storage,
        "debug": debug,
        "max_chars": max_chars,
        "max_active": max_active,
        "requests_per_minute": requests_per_minute,
        "allow_regenerate": allow_regenerate,
        "async_loop": async_loop,
        "max_workers": max_workers,
        "file_mapper": file_mapper,
        "input_mapper": input_mapper,
        "output_mapper": output_mapper,
        "context": context,
        "history_mapper": history_mapper,
    }
    if type(asgi) is not bool:
        raise TypeError("Set asgi to True or False.")
    if share is not None:
        if type(share) is not bool:
            raise TypeError("Set share to True or False.")
        options["share"] = share
    if asgi:
        if any(v is not None for v in (host, port, open_browser)) or share:
            raise ValueError("Configure host, port and browser on the ASGI server.")
        options.pop("share", None)
        return create_app(agent, **options)
    start(agent, host, port, open_browser, options)
