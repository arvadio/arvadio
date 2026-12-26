---
title: Python API and implementation guide
description: Trace every public Arvadio Python entry point, application option and production callback from configuration through execution, storage and rendering.
---
Use this page when deciding where your Python code runs. The [signatures](/signatures.md) give types and defaults. The [HTTP contract](/protocol/) describes the client boundary. This guide follows the implementation in [the Python package](https://github.com/arvadio/arvadio/tree/main/src/arvadio).

## Start from a function

Save this file and run `arvadio run app.py --no-share`. Ask for **search**. An input mapper normalizes the query and the output mapper formats the finished dictionary.

```python title="app.py"
import arvadio

def lookup(service):
    return {"service": service, "owner": {"search": "Catalog"}.get(service)}

def present(result):
    return result["owner"] or "No team is registered for that service."

arvadio.serve(lookup, input_mapper=lambda s: s.strip().lower(),
              output_mapper=present, title="Team directory",
              suggestions=["Search", "Payments"])
```

Choose Payments to test the missing entry. Try extra spaces around SEARCH. Remove the output mapper only after changing lookup to return text. A mapper that needs a complete object cannot incrementally format provider tokens.

## Entry points and process ownership

| Public API | What happens when you call it |
| --- | --- |
| `serve` | Validates UI mode, combines options and hands control to the development launcher. It normally blocks until shutdown. |
| `create_app` | Resolves adapters, validates configuration, creates the UI registry and constructs a FastAPI app with a run manager. Your ASGI server owns the socket and lifespan. |
| `__version__` | Version embedded in the imported module. Compare its file path with your active environment when two installs coexist. |

`serve(agent, asgi=True)` returns the app instead of starting Uvicorn. The `asgi` flag defaults to false. The launcher accepts `host`, `port`, `open_browser` and `share`. With `asgi=True` configure networking on the host server and omit these launcher options. An ASGI host must run lifespan events so the manager can reconcile interrupted work and close resources.

```python
from main import app as graph
import arvadio

application = arvadio.create_app(graph, title="Order desk")
```

Save this as server.py and start `uvicorn server:application --host 127.0.0.1 --port 8501`. For a shared deployment read [production](/production/) before choosing a public endpoint. For a temporary demo [CLI sharing](/cli/) describes link lifetime, DNS and shutdown.

## Agent and transformation options

| Option | Contract and execution point |
| --- | --- |
| `agent` | A compiled graph retains state and interrupt handling. A runnable keeps its invocation protocol. A Python callable is wrapped in RunnableLambda. |
| `adapter` | A callable adapts the supplied agent at construction. A supported string selects an integration that calls a zero-argument factory per turn. |
| `input_mapper` | Converts the current string before ordinary execution. A custom graph mapper must return the graph's accepted state update. |
| `file_mapper` | Receives the prompt and a tuple of UploadedFile objects instead of the ordinary input mapper on file turns. Return the entire workflow input. |
| `output_mapper` | Converts a completed runnable result to a string. A non-string result fails. Graphs use history_mapper instead. |
| `history_mapper` | Given graph values, return chronological pairs with roles user or assistant and string content. Omit private state. |
| `context` | Shared graph runtime context forwarded with execution options. Use immutable policy or configuration here. Resolve caller-specific identity at request time. |
| `async_loop` | A running loop for a graph using asynchronous persistence. Keep it alive for both streaming and state reads. See [async checkpointers](/memory/async/). |

[External adapters](https://github.com/arvadio/arvadio/blob/main/src/arvadio/_external.py) reduce SDK output to a text contract. CrewAI reads raw after kickoff_async, AutoGen uses the last message, LlamaIndex reads response after aquery, OpenAI Agents reads final_output and Pydantic AI reads output. The streaming Pydantic AI path keeps one producer task and a bounded queue of eight text deltas. If your SDK returns typed objects, supply a small custom callable. See the [integration matrix](/compatibility/).

### Uploaded documents

An `UploadedFile` holds name, content_type and data. Each call to `open()` creates an independent BytesIO over the same bytes. The browser sends encoded files for this turn. The decoder keeps the basename, checks the file type and enforces a combined 10 MiB decoded limit. Supported extensions are PDF, TXT, MD, CSV and JSON. The PDF prefix check does not replace a scanner. Use a production scan callback before parsing.

```python
def read_notes(question, files):
    notes = [file.open().read().decode("utf-8") for file in files
             if file.content_type == "text/plain"]
    return {"question": question, "notes": notes}
```

A later turn does not automatically include those bytes. Decide how to retain authorized text, vectors, document identifiers and expiration metadata. [PDF retrieval](/langchain/uploads/) covers chunking, embeddings and citations.

## Streaming, history and interruption

| Option | Effect |
| --- | --- |
| `stream` | Publish intermediate text when true. False still permits final replies, Activity and provider-internal streaming. |
| `stream_nodes` | Filter live graph text by LangGraph node name. Saved history is derived separately. |
| `threads` | Show the conversation sidebar. Hiding it does not remove the thread ID or configure persistence. |
| `storage` | Metadata backend for titles, status, partials and UI state. Use SQLite for a single host. JSON has reduced capabilities. PostgreSQL requires the distributed policy. |
| `db` | Explicitly discover existing personal threads via the graph's saver, its own connection or auto. An unrelated connection is rejected. |
| `history` | auto uses normal discovery rules. local selects personal discovery. browser isolates metadata by browser and cannot be combined with a personal db. |
| `thread_ids` | Optional zero-argument catalog of existing IDs for personal discovery. Use when a saver cannot list roots. |
| `title_model` | Separate runnable invoked after the first successful answer to propose a title. A manual edit wins. The title call can transmit part of the first exchange to another provider. |
| `allow_regenerate` | Enables eligible replay. A graph requires standard message state and a checkpointer. Do not replay irreversible business actions without deduplication. |

[Trace streaming](/runtime/) to see how chunks are coalesced and recovered. [Reopen existing chats](/chat-history/) explains which database owns each record. [Approvals](/workflows/) explains why code before an interrupt can run again.

## Appearance and Activity

| Option | How to choose it |
| --- | --- |
| `brand`, `logo` | Sidebar identity and image path. Ensure the browser can load the asset from the deployed origin. |
| `title`, `description` | Name and optional welcome text. Use the description to tell someone what the assistant can actually do. |
| `placeholder`, `suggestions` | Composer hint and up to four starter prompts. Selecting a suggestion sends its text through the normal submission path. |
| `theme`, `accent` | Choose dark, light or system and a six-digit hexadecimal accent. Test contrast in both color schemes. |
| `font`, `custom_css` | Select system, inter, serif or mono. Only supply trusted CSS. The server checks a 32,768-character limit. |
| `agent_names` | Map internal graph node names to display labels. Filtering still uses the original names. |
| `show_tool_details`, `redact` | Details are off by default. Provide a callable that returns only approved text before enabling them. Tool data may contain private customer information. |
| `debug` | Private development mode with filtered exception details. Disable it on shared services. See [debugging](/diagnostics/). |

## Generative UI APIs

| Name | Contract |
| --- | --- |
| `generative_ui` | off keeps normal text. components enables the declarative catalog. full adds motion and [user-run custom apps](/interactive/#custom-apps). |
| `ui` | Wrap an unbound tool-capable chat model once. The RunnableLambda uses the active graph request's mode and calls the managed invocation helper. Return the entire AIMessage from the node. |
| `invoke_ui` | Lower-level managed invocation with model, messages and optional mode and config. A rejected display request can fall back to text once. |
| `tools` | A static list of default component definitions for manual binding. Handle returned calls and receipts in your graph. |
| `get_tools` | Build a fresh list. Inside a served node it uses current capabilities. Outside a request the default is components. Explicit off returns an empty list. |
| `ui_model` | Optional visualization pass after a workflow has answered. It consumes a prompt and answer excerpt. Consider privacy, latency and cost before enabling it. |
| `components` | Up to 32 aliases with description and renderer. Each renderer must already exist in the client. An alias does not register new executable JavaScript. |
| `assets` | Up to 32 identifiers mapped to same-origin media paths. Register the identifier and serve the actual resource separately. |

Choose a direct model when possible. When you own a graph, place the wrapper in its final answering node. For manual tools see [message receipts](/first-graph/#interactive-tools). The [component reference](/components/) covers accepted inputs and the revision protocol.

## Limits and deployment policy

The development manager checks `max_chars` (16,000), `max_active` (3 per owner), `requests_per_minute` (30) and `max_workers` (32 per process). These are separate constraints. A free worker does not override an owner limit. Increasing the worker count can exceed your provider allowance.

Pass `production` to create_app to install a `Production` policy. A `Principal` holds tenant, subject and a frozen set of roles. Ownership is derived from tenant and subject. Roles influence your permission decisions. `current_principal` reads the authenticated context in a tool or node. `oidc_identity` creates a verifier using a configured issuer, audience, HTTPS key URL and tenant claim. See [the policy implementation](https://github.com/arvadio/arvadio/blob/main/src/arvadio/policy.py).

| Policy parameters | Implementation boundary |
| --- | --- |
| `authenticate`, `authorize` | Resolve a Principal from the request, then grant individual operations explicitly. Authentication failures and denied permissions stop the request. |
| `graph_version`, `approval_seconds` | Identify compatible graph state and bound the lifetime of a pending approval. Validate deployment upgrades with an interrupted thread. |
| `timeout_seconds`, `recursion_limit` | The monitor requests cancellation on deadline. LangGraph enforces a step bound. Blocking dependencies need their own timeouts. |
| `tenant_limit`, `max_tools`, `max_model_calls`, `max_tokens` | Bound tenant concurrency and callback-observed run costs. Token accounting depends on usage reported by the provider. |
| `scan`, `purge` | Check uploads before use and provide deletion handling for application-owned data. Deleting sidebar metadata alone cannot erase a separate business store. |
| `ready`, `observe` | Supply a dependency readiness check and a terminal run observer. Keep metrics free of prompt text. |
| `resolve`, `worker_mode` | For PostgreSQL, resolve users again in workers. Choose api, worker or both. A worker-only process exposes health and readiness routes. |
| `lease_seconds`, `max_attempts` | Claims expire without a heartbeat. A fencing value prevents stale writes. Distributed graphs require a shared durable saver and one attempt. |

For a real service, start with [single-host requirements](/production/), [PostgreSQL coordination](/distributed/) and [operational checks](/operations/). Test repeated requests and process restarts against your own database and tools.

<span id="development-branch-options"></span>

## Options added in 0.11.1

These additions are available in Arvadio 0.11.1. The 0.11.0 wheel supports the original string modes.

```python
import arvadio

layout = arvadio.Playground(
    chat_width=820, new_chat="New case", welcome="Which shipment needs attention?",
    composer_note="Use a sample tracking number.", attachments=False,
)
arvadio.serve(lambda prompt: "Received " + prompt, playground=layout)
```

FastAPI serializes the validated `Playground` settings into `/api/config`. The `playground` argument configures the browser. The React client applies widths in pixels, labels and language on startup. Disabling attachments removes the browser attachment adapter. Enforce upload authorization separately on the server.

Pass `generative_ui=arvadio.Display(mode="components", intent="explicit")` to offer display tools for requests beginning with `/ui`. A plain function like the one above still returns text. Use a tool-capable model for generation. The `Display` include and exclude lists narrow the server catalog. A `ComponentRegistry` lets trusted Python code compose validated primitives from typed props. Renderers must be pure because validation and replay may run repeatedly.
