---
title: Python API
---
## arvadio.serve

`serve(agent, *, host=None, port=None, open_browser=None, **options)` starts a blocking Uvicorn server. Defaults to loopback and port 8501. Run as a script or through the CLI.

## arvadio.create_app

Returns the FastAPI app without starting a server. Both entry points accept these options.

| Option | Purpose |
| --- | --- |
| agent | Compiled LangGraph graph, LangChain runnable or Python callable |
| title, description, placeholder | App name, greeting and composer prompt |
| accent, suggestions | Hex color and up to four prompts |
| threads | Show the conversation sidebar by default |
| db, history, thread_ids | Personal discovery and optional thread catalog |
| storage | SQLite sidebar file, or JSON for small single-process browser apps |
| stream, stream_nodes | Stream by default, optionally filter node names |
| async_loop | Running loop that owns asynchronous database resources |
| input_mapper, history_mapper | Adapt custom graph state |
| max_chars | Maximum prompt length, default 16000 |
| max_active, max_workers | Concurrent runs per owner and process, default 3 and 32 |
| requests_per_minute | Submissions per owner, default 30 |
| allow_regenerate | Enable replay for eligible checkpoints, default false |
| title_model | Separate runnable with invoke for conversation titles |
| agent_names | Map node names to display labels |
| show_tool_details, redact | Opt in to filtered activity details |
| debug | Show exception type and stack locations for development |

A callable receives the current prompt. It must manage any model context it needs. A checkpointed graph receives a new user message under its existing thread ID.
