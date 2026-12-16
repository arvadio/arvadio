---
title: Python API
description: Explore arvadio.serve, arvadio.create_app and UploadedFile with Python examples for chat, storage, callbacks and uploads.
---
[Follow the full request path](/runtime/) · [Every Python option](/api-internals/) · [Every UI component](/components/) · [Debug a provider failure](/diagnostics/)

[PyPI 0.11.0 Python signatures](/releases/0.11.0/signatures.md) · [PyPI 0.11.0 OpenAPI](/releases/0.11.0/openapi.json)

[Source signatures and defaults](/signatures.md) · [OpenAPI](/openapi.json) · [HTTP and SSE](/protocol/) · [Version changes](/versions/)

Arvadio 0.11.0 includes [interactive responses](/interactive/), themes, adapters and `asgi=True`. For older installations see [0.9.0 signatures](/releases/0.9.0/signatures.md).

## Minimal call

Save this as `app.py` and run `arvadio run app.py --no-share` or `uv run arvadio run app.py --no-share`. Send `hello` and expect **5 characters**.

```python title="app.py"
import arvadio

def measure(prompt: str) -> str:
    return f"{len(prompt)} characters"

arvadio.serve(measure, title="Character count", max_chars=2000)
```

## arvadio.serve

`serve(agent, *, host=None, port=None, open_browser=None, share=None, **options)` starts a blocking Uvicorn server. Uses port 8501. [Temporary sharing](/cli/) is opt-in from 0.9. Use `share=False` for a private launch. Run as a script or through the CLI.

## arvadio.create_app

Returns the FastAPI app without starting a server. Both entry points accept these options.

| Option | Purpose |
| --- | --- |
| agent | Compiled LangGraph graph, LangChain runnable or Python callable |
| production | A Production policy for mounted HTTPS services in 0.9. Invalid settings raise ValueError or TypeError before startup. |
| brand, logo | Sidebar label and local image URL in 0.9 |
| file_mapper | Convert documents and question to workflow input |
| title, description, placeholder | App name, greeting and composer prompt |
| accent, suggestions | Hex color and up to four prompts |
| threads | Show the conversation sidebar by default |
| db, history, thread_ids | Personal discovery and optional thread catalog |
| storage | SQLite sidebar file, or JSON for small single-process browser apps |
| stream, stream_nodes | Stream by default, optionally filter node names |
| async_loop | Running loop that owns asynchronous database resources |
| input_mapper | Convert a prompt into the input expected by a runnable or graph |
| output_mapper | Format a completed non-graph result as text |
| history_mapper | Map graph state to ordered user and assistant text rows |
| context | Shared server-defined graph runtime context |
| max_chars | Maximum prompt length, default 16000 |
| max_active, max_workers | Concurrent runs per owner and process, default 3 and 32 |
| requests_per_minute | Submissions per owner, default 30 |
| allow_regenerate | Enable replay for eligible checkpoints, default false |
| title_model | Separate runnable with invoke for conversation titles |
| agent_names | Map node names to display labels |
| show_tool_details, redact | Opt in to filtered activity details |
| debug | Show exception type and stack locations for development |

A callable receives the current prompt. It must manage any model context it needs. A checkpointed graph receives a new user message under its existing thread ID.

## Select the right callback

```python
import arvadio

def score(record):
    return {"words": len(record["body"].split())}

api = arvadio.create_app(
    score,
    input_mapper=lambda prompt: {"body": prompt},
    output_mapper=lambda result: f"Words: {result['words']}",
)
```

Use a graph history mapper for saved state instead of an output mapper. See the [compatibility matrix](/compatibility/) for supported combinations.

## Document input

Pass `file_mapper(question, files)` to either entry point to enable [PDF and text uploads](/langchain/uploads/). It receives a tuple of `arvadio.UploadedFile` objects and returns the runnable input or graph update. With no attachment the usual `input_mapper` is used. Disable regeneration for file-based inputs because the original bytes are not saved.

## Three examples to try

1. Use a string function for a fixed FAQ. Check that its return value appears as one assistant reply.
2. Pass an existing graph to serve and set a title. The node code stays unchanged.
3. Use create_app when your ASGI host owns the server lifecycle. Exercise the returned app with a test client.
