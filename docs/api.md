# API reference

## claris.serve

```text
claris.serve(agent: Any, *, title: str = 'Claris', db: Any = None, suggestions: list[str] | None = None, description: str | None = None, stream: bool = True, stream_nodes: list[str] | None = None, threads: bool = True, title_model: Any = None, agent_names: dict[str, str] | None = None, show_tool_details: bool = False, redact: collections.abc.Callable[[str], str] | None = None, storage: str | os.PathLike | None = None, debug: bool = False, max_chars: int = 16000, max_active: int = 3, requests_per_minute: int = 30, allow_regenerate: bool = False, async_loop: asyncio.events.AbstractEventLoop | None = None, max_workers: int = 32, input_mapper: collections.abc.Callable[[str], dict] | None = None, history_mapper: collections.abc.Callable[[dict], list[tuple[str, str]]] | None = None) -> None
```

Call once at the top level of your Streamlit script. Returns None. Outside Streamlit it prints startup instructions. Unsupported agents and non-boolean switches raise TypeError. Invalid labels, limits, paths, title models and option combinations raise ValueError. Runtime failures appear in the conversation.

See [configuration](configuration.md) for option types, [quickstart](quickstart.md) for complete examples and [graph integration](langgraph.md) for the expected state shape.

## claris.__version__

A string containing the installed semantic version. Use `claris --version` from the command line.
