# Arvadio

> Arvadio — AI Agent Development Toolkit. Build beyond the prototype. A local development playground for Python agents with LangChain and LangGraph. Official documentation for the arvadio Python package. Published release: 0.11.1.

## Install and verify

- [Official PyPI package](https://pypi.org/project/arvadio/)
- [Live release metadata](https://pypi.org/pypi/arvadio/json)
- [Release 0.11.1](https://pypi.org/project/arvadio/0.11.1/)
- [Shipment lookup with LangGraph](https://arvadio.github.io/markdown/examples.md)
- [SQLite refund approval and resumption](https://arvadio.github.io/markdown/support-desk.md)
- [Interactive finance dashboard](https://arvadio.github.io/markdown/meridian.md)
- [Two-hour synthetic load test and limitations](https://arvadio.github.io/markdown/operations.md)
- [Installation](https://arvadio.github.io/markdown/installation.md)
- [Runnable offline quickstart](https://arvadio.github.io/markdown/quickstart.md)

Use Python 3.11–3.14. Install with pip install arvadio or uv add arvadio.
Check the installed version with arvadio --version. The import is arvadio.
The PyPI wheel includes the React UI and FastAPI server. Node.js is unnecessary.
Arvadio 0.11.1 includes PostgreSQL worker coordination, generative UI and agent adapters. Use generative_ui="full" for user-run custom HTML previews with create_custom_app. Review generated code before running it.

- [PyPI 0.11.1 Python signatures and defaults](https://arvadio.github.io/releases/0.11.1/signatures.md)
- [PyPI 0.11.1 OpenAPI contract](https://arvadio.github.io/releases/0.11.1/openapi.json)
- [Current Python signatures including Display, ComponentRegistry and Playground. Check the installed version first](https://arvadio.github.io/signatures.md)
- [LangGraph UI binding and fallback](https://arvadio.github.io/markdown/first-graph.md)
- [Configuration and runtime errors](https://arvadio.github.io/markdown/errors.md)

For interactive UI install the PyPI release:
python -m pip install -U "arvadio==0.11.1"
Wrap your chat model once with model = arvadio.ui(llm). Inside the graph call model.invoke(state["messages"]).
Pass the entire AIMessage through state and serve the graph with generative_ui="components".
The separate ui_model is optional. For manual binding inside a served node use llm.bind_tools(arvadio.get_tools()).

## Start a local app without an API key

Save as app.py and run arvadio run app.py --no-share.

```python
import arvadio

def track(message: str) -> str:
    orders = {"A104": "Packed", "B225": "In transit"}
    return orders.get(message.strip().upper(), "Check the order ID.")

arvadio.serve(track, title="Order lookup", share=False)
```

## Connect a LangGraph workflow


Keep the workflow in main.py and import it from app.py. For an existing compiled graph named app, use:

```python
import arvadio
from main import app

arvadio.serve(app, share=False)
```

Run arvadio run app.py --no-share for private development. Arvadio 0.8.0 enables temporary links by default. From 0.9, sharing requires explicit opt-in.
For FastAPI integration, use arvadio.create_app(app). Keep model keys on the server.

- [Official site](https://arvadio.github.io/)
- [Python source](https://github.com/arvadio/arvadio)
- [All guides in one file](https://arvadio.github.io/llms-full.txt)

---

# Arvadio 0.11.1 · Python signatures

## arvadio.create_app

Build an ASGI app around a compiled graph or runnable.

```python
create_app(
    agent: Any,
    *,
    generative_ui: Union[Literal['off', 'components', 'full'], arvadio.display.Display] = 'off',
    theme: Literal['dark', 'light', 'system'] = 'dark',
    ui_model: Any = None,
    components: dict[str, dict[str, str]] | arvadio.display.ComponentRegistry | None = None,
    assets: dict[str, str] | None = None,
    font: Literal['system', 'inter', 'serif', 'mono'] = 'inter',
    custom_css: str | None = None,
    adapter: Union[collections.abc.Callable[[Any], Any], Literal['crewai', 'autogen', 'pydantic_ai', 'pydantic_ai_stream', 'llama_index', 'llama_index_stream', 'openai_agents_stream', 'openai_agents'], NoneType] = None,
    production: arvadio.policy.Production | None = None,
    brand: str = 'Arvadio',
    logo: str = './logo.png',
    title: str = 'Arvadio',
    playground: arvadio.display.Playground | None = None,
    db: Any = None,
    history: str = 'auto',
    thread_ids: collections.abc.Callable[[], collections.abc.Iterable[str]] | None = None,
    accent: str = '#af92ff',
    placeholder: str = 'Ask anything',
    suggestions: list[str] | None = None,
    description: str | None = None,
    stream: bool = True,
    stream_nodes: list[str] | None = None,
    threads: bool = True,
    title_model: Any = None,
    agent_names: dict[str, str] | None = None,
    show_tool_details: bool = False,
    redact: collections.abc.Callable[[str], str] | None = None,
    storage: str | os.PathLike | None = None,
    debug: bool = False,
    max_chars: int = 16000,
    max_active: int = 3,
    requests_per_minute: int = 30,
    allow_regenerate: bool = False,
    async_loop: asyncio.events.AbstractEventLoop | None = None,
    max_workers: int = 32,
    file_mapper: collections.abc.Callable[[str, tuple[arvadio.UploadedFile, ...]], typing.Any] | None = None,
    input_mapper: collections.abc.Callable[[str], typing.Any] | None = None,
    output_mapper: collections.abc.Callable[[typing.Any], str] | None = None,
    context: Any = None,
    history_mapper: collections.abc.Callable[[typing.Any], list[tuple[str, str]]] | None = None,
)
```

## arvadio.serve

Serve a function, runnable or graph with the bundled chat client.

generative_ui defaults to off. Use components with a tool-capable chat
model or full for user-run custom apps and motion previews on compatible clients.
ui_model optionally adds a model call for opaque agents. See create_app
for history, storage, workflow and branding options.

```python
serve(
    agent: Any,
    *,
    generative_ui: Union[Literal['off', 'components', 'full'], arvadio.display.Display] = 'off',
    theme: Literal['dark', 'light', 'system'] = 'dark',
    ui_model: Any = None,
    components: dict[str, dict[str, str]] | arvadio.display.ComponentRegistry | None = None,
    assets: dict[str, str] | None = None,
    font: Literal['system', 'inter', 'serif', 'mono'] = 'inter',
    custom_css: str | None = None,
    adapter: Union[collections.abc.Callable[[Any], Any], Literal['crewai', 'autogen', 'pydantic_ai', 'pydantic_ai_stream', 'llama_index', 'llama_index_stream', 'openai_agents_stream', 'openai_agents'], NoneType] = None,
    asgi: bool = False,
    production: arvadio.policy.Production | None = None,
    title: str = 'Arvadio',
    host: str | None = None,
    port: int | None = None,
    open_browser: bool | None = None,
    brand: str = 'Arvadio',
    logo: str = './logo.png',
    share: bool | None = None,
    playground: arvadio.display.Playground | None = None,
    db: Any = None,
    history: str = 'auto',
    thread_ids: collections.abc.Callable[[], collections.abc.Iterable[str]] | None = None,
    accent: str = '#af92ff',
    placeholder: str = 'Ask anything',
    suggestions: list[str] | None = None,
    description: str | None = None,
    stream: bool = True,
    stream_nodes: list[str] | None = None,
    threads: bool = True,
    title_model: Any = None,
    agent_names: dict[str, str] | None = None,
    show_tool_details: bool = False,
    redact: collections.abc.Callable[[str], str] | None = None,
    storage: str | os.PathLike | None = None,
    debug: bool = False,
    max_chars: int = 16000,
    max_active: int = 3,
    requests_per_minute: int = 30,
    allow_regenerate: bool = False,
    async_loop: asyncio.events.AbstractEventLoop | None = None,
    max_workers: int = 32,
    file_mapper: collections.abc.Callable[[str, tuple[arvadio.UploadedFile, ...]], typing.Any] | None = None,
    input_mapper: collections.abc.Callable[[str], typing.Any] | None = None,
    output_mapper: collections.abc.Callable[[typing.Any], str] | None = None,
    context: Any = None,
    history_mapper: collections.abc.Callable[[typing.Any], list[tuple[str, str]]] | None = None,
)
```

## arvadio.get_tools

Return fresh LangChain function definitions for a model you own.

```python
get_tools(
    mode: Optional[Literal['off', 'components', 'full']] = None,
)
```

## arvadio.ui

Wrap a LangChain model once. Use normal invoke/ainvoke and inherit serve's mode.

```python
ui(
    model,
)
```

## arvadio.invoke_ui

Call one unbound chat model in a graph node. Preserve developer messages exactly.

```python
invoke_ui(
    model,
    messages,
    *,
    mode: Optional[Literal['off', 'components', 'full']] = None,
    config=None,
)
```

## arvadio.Display

Server-side ceilings. A model can never expand the selected catalog.

```python
Display(
    *,
    mode: Literal['off', 'components', 'full'] = 'off',
    include: list[str] | None = None,
    exclude: list[str] = <factory>,
    tool_schema: Literal['compact', 'typed', 'simple'] = 'compact',
    drop_table_chart_hints: bool = False,
    retry_without_ui: bool = False,
    intent: Union[Literal['auto', 'always', 'explicit'], collections.abc.Callable[[str], bool]] = 'auto',
    verify_display: collections.abc.Callable[[dict], bool] | None = None,
    repair: collections.abc.Callable[[dict, str], dict] | None = None,
    project: collections.abc.Callable[[str, str], str] | None = None,
    max_bytes: Annotated[int, Ge(ge=256), Le(le=32768)] = 32768,
)
```

## arvadio.Playground

Stable shell options. The server still enforces all access policies.

```python
Playground(
    *,
    sidebar_width: Annotated[int, Ge(ge=200), Le(le=360)] = 268,
    chat_width: Annotated[int, Ge(ge=480), Le(le=1200)] = 760,
    radius: Annotated[int, Ge(ge=0), Le(le=32)] = 26,
    spacing: Annotated[int, Ge(ge=8), Le(le=32)] = 15,
    new_chat: Annotated[str, MinLen(min_length=1), MaxLen(max_length=48)] = 'New chat',
    search: Annotated[str, MinLen(min_length=1), MaxLen(max_length=48)] = 'Search chats',
    welcome: Annotated[str, MaxLen(max_length=256)] = '',
    composer_note: Annotated[str, MaxLen(max_length=180)] = '',
    locale: Annotated[str, _PydanticGeneralMetadata(pattern='^[a-zA-Z]{2,3}(-[a-zA-Z0-9]{2,8})*$')] = 'en',
    attachments: bool = True,
    inspector: Literal['left', 'right'] = 'right',
    favicon: Annotated[str | None, _PydanticGeneralMetadata(pattern='^(?:\\./|/)[a-zA-Z0-9_-][a-zA-Z0-9_/-]*\\.(png|svg|webp|ico)$')] = None,
)
```

## arvadio.ComponentRegistry

Trusted Python renderers must be pure. They receive only validated props.

```python
ComponentRegistry(
)
```

## arvadio.Production

Explicit fail-closed profile for a TLS-terminated ASGI service.

```python
Production(
    authenticate: 'Callable[[Request], Principal | None]',
    authorize: 'Callable[[Principal, str], bool]',
    graph_version: 'str',
    timeout_seconds: 'int' = 300,
    approval_seconds: 'int' = 900,
    tenant_limit: 'int' = 8,
    recursion_limit: 'int' = 25,
    max_tools: 'int' = 16,
    max_model_calls: 'int' = 16,
    max_tokens: 'int' = 32000,
    scan: 'Callable[[Principal, UploadedFile], bool] | None' = None,
    ready: 'Callable[[], bool] | None' = None,
    observe: 'Callable[[dict], None] | None' = None,
    purge: 'Callable[[Principal, str], None] | None' = None,
    resolve: 'Callable[[str, str], Principal | None] | None' = None,
    worker_mode: 'str' = 'both',
    lease_seconds: 'int' = 15,
    max_attempts: 'int' = 1,
)
```

## arvadio.Principal

Principal(tenant: 'str', subject: 'str', roles: 'frozenset[str]' = frozenset())

```python
Principal(
    tenant: 'str',
    subject: 'str',
    roles: 'frozenset[str]' = frozenset(),
)
```

## arvadio.UploadedFile

UploadedFile(name: str, content_type: str, data: bytes)

```python
UploadedFile(
    name: str,
    content_type: str,
    data: bytes,
)
```

## arvadio.current_principal

Available inside authenticated requests, workflow nodes and tools.

```python
current_principal(
)
```

## arvadio.oidc_identity

Verify RS256 access tokens using a fixed issuer, audience and JWKS endpoint.

```python
oidc_identity(
    issuer: 'str',
    audience: 'str',
    jwks_url: 'str',
    *,
    tenant_claim: 'str' = 'tenant_id',
)
```

---

# Python API and implementation guide

Source: https://arvadio.github.io/api-internals/

Trace every public Arvadio Python entry point, application option and production callback from configuration through execution, storage and rendering.

Use this page when deciding where your Python code runs. The [signatures](https://arvadio.github.io/signatures.md) give types and defaults. The [HTTP contract](https://arvadio.github.io/protocol/) describes the client boundary. This guide follows the implementation in [the Python package](https://github.com/arvadio/arvadio/tree/main/src/arvadio).

## Start from a function

Save this file and run `arvadio run app.py --no-share`. Ask for **search**. An input mapper normalizes the query and the output mapper formats the finished dictionary.

**app.py**

```python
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

Save this as server.py and start `uvicorn server:application --host 127.0.0.1 --port 8501`. For a shared deployment read [production](https://arvadio.github.io/production/) before choosing a public endpoint. For a temporary demo [CLI sharing](https://arvadio.github.io/cli/) describes link lifetime, DNS and shutdown.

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
| `async_loop` | A running loop for a graph using asynchronous persistence. Keep it alive for both streaming and state reads. See [async checkpointers](https://arvadio.github.io/memory/async/). |

[External adapters](https://github.com/arvadio/arvadio/blob/main/src/arvadio/_external.py) reduce SDK output to a text contract. CrewAI reads raw after kickoff_async, AutoGen uses the last message, LlamaIndex reads response after aquery, OpenAI Agents reads final_output and Pydantic AI reads output. The streaming Pydantic AI path keeps one producer task and a bounded queue of eight text deltas. If your SDK returns typed objects, supply a small custom callable. See the [integration matrix](https://arvadio.github.io/compatibility/).

### Uploaded documents

An `UploadedFile` holds name, content_type and data. Each call to `open()` creates an independent BytesIO over the same bytes. The browser sends encoded files for this turn. The decoder keeps the basename, checks the file type and enforces a combined 10 MiB decoded limit. Supported extensions are PDF, TXT, MD, CSV and JSON. The PDF prefix check does not replace a scanner. Use a production scan callback before parsing.

```python
def read_notes(question, files):
    notes = [file.open().read().decode("utf-8") for file in files
             if file.content_type == "text/plain"]
    return {"question": question, "notes": notes}
```

A later turn does not automatically include those bytes. Decide how to retain authorized text, vectors, document identifiers and expiration metadata. [PDF retrieval](https://arvadio.github.io/langchain/uploads/) covers chunking, embeddings and citations.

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

[Trace streaming](https://arvadio.github.io/runtime/) to see how chunks are coalesced and recovered. [Reopen existing chats](https://arvadio.github.io/chat-history/) explains which database owns each record. [Approvals](https://arvadio.github.io/workflows/) explains why code before an interrupt can run again.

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
| `debug` | Private development mode with filtered exception details. Disable it on shared services. See [debugging](https://arvadio.github.io/diagnostics/). |

## Generative UI APIs

| Name | Contract |
| --- | --- |
| `generative_ui` | off keeps normal text. components enables the declarative catalog. full adds motion and [user-run custom apps](https://arvadio.github.io/interactive/#custom-apps). |
| `ui` | Wrap an unbound tool-capable chat model once. The RunnableLambda uses the active graph request's mode and calls the managed invocation helper. Return the entire AIMessage from the node. |
| `invoke_ui` | Lower-level managed invocation with model, messages and optional mode and config. A rejected display request can fall back to text once. |
| `tools` | A static list of default component definitions for manual binding. Handle returned calls and receipts in your graph. |
| `get_tools` | Build a fresh list. Inside a served node it uses current capabilities. Outside a request the default is components. Explicit off returns an empty list. |
| `ui_model` | Optional visualization pass after a workflow has answered. It consumes a prompt and answer excerpt. Consider privacy, latency and cost before enabling it. |
| `components` | Up to 32 aliases with description and renderer. Each renderer must already exist in the client. An alias does not register new executable JavaScript. |
| `assets` | Up to 32 identifiers mapped to same-origin media paths. Register the identifier and serve the actual resource separately. |

Choose a direct model when possible. When you own a graph, place the wrapper in its final answering node. For manual tools see [message receipts](https://arvadio.github.io/first-graph/#interactive-tools). The [component reference](https://arvadio.github.io/components/) covers accepted inputs and the revision protocol.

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

For a real service, start with [single-host requirements](https://arvadio.github.io/production/), [PostgreSQL coordination](https://arvadio.github.io/distributed/) and [operational checks](https://arvadio.github.io/operations/). Test repeated requests and process restarts against your own database and tools.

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

---

# Reopen existing conversations

Source: https://arvadio.github.io/chat-history/

Connect an existing SQLite checkpointer without copying messages or changing thread IDs.

If your application already exports `app` and `conn`, skip to step 2. Run from the original working directory. Opening a relative SQLite path from a different folder can create an empty database.

:::caution[Personal databases only]
Every browser reaching a personal history server can see all discoverable threads. Use it on a private computer with a database that belongs to one person. Keep it off networks, tunnels and reverse proxies.
:::

## 1. Check the LangGraph connection

Install the [SQLite extra](https://arvadio.github.io/installation/). For a new project, the following graph keeps an ongoing list of handover notes. For an existing project, retain its schema and compiled graph. Do not attach this demonstration graph to an unrelated database.

**main.py**

```python
import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, MessagesState, StateGraph

conn = sqlite3.connect("handover.db", check_same_thread=False)

def summarize(state):
    notes = [m.text for m in state["messages"] if m.type == "human"]
    return {"messages": [("assistant", "\n".join(f"- {note}" for note in notes))]}

builder = StateGraph(MessagesState)
builder.add_node("chat", summarize)
builder.add_edge(START, "chat")
app = builder.compile(checkpointer=SqliteSaver(conn))
```

Check the active filename locally with `print(conn.execute("PRAGMA database_list").fetchall())`. Verify that it points at your original file.

## 2. Connect Arvadio

**app.py**

```python
import arvadio
from main import app, conn

arvadio.serve(app, db=conn, title="My Chatbot", stream_nodes=["chat"])
```

## 3. Resume a thread

Run `uv run arvadio run app.py --no-share`. Select an earlier title in the sidebar and send a follow-up. Arvadio passes the original thread ID to the graph. Omit `stream_nodes` if your graph uses different node names. The refresh control discovers threads created outside the app.

## Pick a history mode

- **Personal** — `history="local"` finds the graph's saver directly. Equivalent to `db="auto"`. You can also pass the saver object. Refresh the sidebar to discover conversations added elsewhere.
- **Browser** — omit both settings. A browser cookie selects its sidebar. Existing unindexed conversations stay private. Use this mode on shared databases. It is not account authentication.
- **Temporary** — compile with `InMemorySaver()`. The graph state disappears on restart. Leave storage unset so the sidebar disappears too.

Arvadio uses the original thread ID for subsequent turns. It stores titles, pins, execution state and incomplete replies separately in `.arvadio/`. Removing a conversation hides it from that sidebar. It does not delete the graph checkpoints. Use a different `storage` path for each graph and database.

## PostgreSQL, MongoDB and custom stores

Compile your graph using the saver supplied by your database integration, complete any provider setup and keep its connection alive. Use the same call for both databases.

```python
arvadio.serve(agent=app, history="local", storage=".arvadio/personal.sqlite")
```

Synchronous savers need `list(None)` to enumerate root threads. Asynchronous savers need `alist(None)` and a running background event loop passed as `async_loop`. A large database may contain thousands of checkpoints per conversation. To avoid scanning every checkpoint, provide a function returning unique thread IDs, oldest first, from your own indexed catalog.

```python
arvadio.serve(agent=app, history="local", thread_ids=list_my_thread_ids)
```

This interface requires a compatible LangGraph saver. An arbitrary database URL or non-LangGraph table needs an application adapter. Missing checkpoints, overwritten files and expired memory sessions cannot be recovered from the sidebar.

## Private LAN

`db=conn` imports personal history across all local browsers. Arvadio prevents exposing that catalog on a network interface. You can retain the SQLite checkpointer and use a separate browser index.

1. Stop the app. Back up the checkpoint database and existing Arvadio index. Keep the original local entry point for personal history.
2. Keep the graph compiled with its existing durable saver in `main.py`. Create a second entry point named `lan.py` and omit `db`, `thread_ids` and `history="local"`.

```python
import arvadio
from main import app

arvadio.serve(
    app,
    title="Team assistant",
    history="browser",
    storage=".arvadio/lan-index.sqlite",
    share=False,
)
```

3. Start with `arvadio run lan.py --host 0.0.0.0 --no-share`. Use the full Network link on a trusted private network. Leave debug mode off. The invitation expires after an hour. A restart issues a new link.
4. Send a test message, restart with the same paths and reopen the new link in the same browser profile at the same address. The profile's chat should return. A fresh browser starts with its own empty list.

The checkpoint saver holds graph state. The new SQLite index associates chats with browser cookies. Clearing cookies loses that association. Existing personal chats stay private and are not automatically assigned to LAN users. For sensitive data, use separate databases, HTTPS and [authenticated deployment](https://arvadio.github.io/production/). Browser separation alone does not establish a person's identity. To move old threads to named accounts, verify ownership and implement an explicit migration in your application.

## Three examples to try

1. Start in the original project folder and find a thread you recognize.
2. Add a message, restart with the same connection and verify that the new turn appears once.
3. If the sidebar is empty, compare the absolute database path with the original process before creating more chats.

## What each database actually stores

When you call `arvadio.serve(app, db=conn)`, the connection must be the one already attached to the graph's saver. The personal catalog reads through that graph. Arvadio does not copy your messages into a second graph database.

| Question | Where the answer comes from |
| --- | --- |
| Which conversations appear in this sidebar? | The metadata store's chats rows filtered by owner |
| What did a checkpointed graph remember? | The graph's current state for configurable.thread_id |
| Which run is active? | The execution ID and status in the manager and run ledger |
| Which UI values were edited? | The saved component state and revision in metadata |
| Can the browser reconnect mid-answer? | The current partial and, with SQLite, recent sequence frames |

For an attached durable saver the default sidebar file lives under .arvadio. Its stem uses the first 16 hex characters of a SHA-256 digest of the resolved launch path. A personal index adds .local. Moving the script or changing the working directory can select a new file. Set an explicit storage path if you need a stable index. With no saver or an InMemorySaver the default metadata database is in memory. A persistent sidebar does not make an in-memory checkpointer durable.

### How existing IDs are found

The [discovery code](https://github.com/arvadio/arvadio/blob/main/src/arvadio/migration.py) checks for a SQLite checkpoints table, selects root checkpoints with an empty namespace, groups by thread ID and orders by the most recent row ID. Subgraph checkpoints do not become separate chats. Other savers use list or alist and their checkpoint timestamps. A custom thread_ids catalog can provide IDs when enumeration is unsupported.

A refresh reconciles the catalog with the saver. Selecting a chat reads the current snapshot and maps it to a display history. If a title exists but messages are absent, inspect the state keys and history_mapper. If the state exists but the sidebar is empty, compare the launch path, metadata path, browser profile and history mode before changing the saver. See [how a new thread is created](https://arvadio.github.io/runtime/).

---

# Command line

Source: https://arvadio.github.io/cli/

Run a Python file with project-specific server settings.

## Run the example

From the project directory, run `uv run arvadio run app.py --no-share --port 8700 --no-browser` and open http://127.0.0.1:8700.

**app.py**

```python
import arvadio

arvadio.serve(lambda prompt: "Server is ready.", title="Local app")
```

## Commands and flags

| Command or flag | Effect |
| --- | --- |
| arvadio run app.py --no-share | Start the script and open a browser on supported desktops |
| --port 8700 | Select an available port |
| --debug | Show local stack locations for startup and run failures. See [error codes](https://arvadio.github.io/errors/). |
| --no-browser | Print the URL without opening it |
| --no-share | Disable automatic LAN and Cloudflare sharing |
| --share | Request LAN and Cloudflare links |
| --network | Bind to all IPv4 interfaces for a trusted network |
| --host 127.0.0.1 | Bind to a specific address |
| arvadio docs | Open https://arvadio.github.io/ and print guide links in 0.11.1 |
| arvadio docs --export arvadio.md | Save an offline copy for a coding assistant or a laptop without internet (0.11.1+) |
| arvadio docs cli | Open [server flags](https://arvadio.github.io/cli/#commands-and-flags) in 0.11.1 |
| arvadio docs errors | Open [error explanations](https://arvadio.github.io/errors/) in 0.11.1 |
| arvadio docs first-graph | Open the [LangGraph guide](https://arvadio.github.io/first-graph/#interactive-tools) in 0.11.1 |
| arvadio --version | Print the installed version |

Save defaults in arvadio.toml beside the script. CLI flags override file settings. Explicit values passed to serve take priority. For an app using `db=conn`, follow [private LAN migration](https://arvadio.github.io/chat-history/#private-lan) before enabling network access.

## Next steps

[Server configuration](https://arvadio.github.io/deployment/) · [Python API](https://arvadio.github.io/reference/)

## Share a running app

**Version 0.11.1 defaults to localhost.** Version 0.8.0 opens links automatically unless you use `--no-share`. In both versions use `uv run arvadio run app.py --share` to request all three routes. Keep the terminal running while others use the app.

| Terminal row | Who can open it |
| --- | --- |
| Local | Open `http://127.0.0.1:8501` on this computer. |
| Network | Copy the complete HTTP link to a device on the same trusted LAN. A firewall may block inbound traffic. |
| Cloudflare | Copy the complete temporary HTTPS link after the tunnel connects. No deployment or Cloudflare account is required. |

**Treat both share links as private.** Include the entire `#share=` suffix. Anyone with the link can call the app, use its tools and incur provider charges. LAN HTTP is unencrypted. Cloudflare handles tunnel traffic. Separate browser histories do not protect data your own tools return. Stop the server with Ctrl+C to revoke links. Restarting creates new links.

Use `uv run arvadio run app.py --no-share` for private work. To keep this setting in a project, save the following in `arvadio.toml`.

```toml
[server]
share = false
```

Personal database history and debug mode stay local. In 0.9, invitation links expire after one hour or when the process stops. `--share` explicitly requests both links. `--network` alone retains LAN-only mode for trusted networks with an invitation code in 0.9. Avoid explicit public binds for private apps.

### Cloudflare

In 0.11.1, registration and verification are separate. Arvadio waits for a registered tunnel and checks whether the public HTTPS address reaches this instance. If local DNS repeatedly fails, it keeps the tunnel open and prints an **unverified** link. Try it from a phone on mobile data. The hostname can take time to appear. A registered link alone does not guarantee reachability. If registration itself fails there is no usable link. Press Ctrl+C once and wait for “Arvadio stopped.” before restarting.

If the browser reports `DNS_PROBE_POSSIBLE`, check that the server is still running and copy its latest complete link. A DNS lookup can work on the server and fail on a different network. If your network blocks temporary tunnel domains, use the Network link on a trusted LAN or a hosted HTTPS deployment. Keep the invitation suffix private. Restart to invalidate a link that was accidentally shared.

### When the tunnel is unavailable

Arvadio looks for `cloudflared` on PATH. On supported Linux, macOS and Windows machines it can download a pinned Cloudflare release on first use, verify its SHA-256 and cache the executable under `~/.arvadio/bin`. If installation fails, [install cloudflared](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/downloads/) and restart. Check outbound network access and Cloudflare’s Quick Tunnel configuration restrictions. Local chat works even if sharing fails.

[Quick Tunnels](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/do-more-with-tunnels/trycloudflare/) are temporary and do not support SSE. The client polls for updates every half second during a remote reply. Local and network connections use SSE. See [deployment](https://arvadio.github.io/deployment/) for persistent services.

## Configuration precedence

The launcher reads the `[server]` section in `arvadio.toml` beside the script. It accepts integer `port` and boolean `open_browser`, `network` and `share`. CLI options override file defaults. The CLI sets `ARVADIO_HOST`, `ARVADIO_PORT`, `ARVADIO_BROWSER`, `ARVADIO_SHARE` and `ARVADIO_DEBUG` for the launched script. Direct Python launches can supply those variables without the CLI. Use 1 for enabled and 0 for disabled switches. Explicit host, port, browser and sharing arguments in `serve` take priority. Debug and personal history restrict network access. Configure `network = false` and `share = false` together for private development. Use `create_app` for the strict HTTPS profile.

## Three examples to try

1. Run arvadio run app.py --no-browser and open the Local URL manually.
2. Run arvadio run app.py --network for a phone on the same trusted Wi-Fi. Use the complete Network link.
3. Run arvadio run app.py --share on sample data and test the Cloudflare link over mobile data. Stop the server to end the demo.

## Report a broken workflow

The terminal prints a [bug report link](https://github.com/arvadio/arvadio/issues/new?template=bug.yml) above the Ctrl+C shortcut. Include the output of `arvadio --version`, a small example, the expected result and what happened. Remove tokens, share URLs and customer data. For a failed preview include the browser version, UI mode and any Activity code.

<span id="understand-startup-on-the-development-branch"></span>

## Understand startup

The launcher obtains effective persistence settings after creating the app. **History** describes the audience for conversations. **Chat storage** identifies where Arvadio keeps thread metadata. **Checkpoints** describes the graph saver. A persistent metadata file alone cannot reconstruct an expired in-memory graph. The terminal omits storage paths, credentials and connection strings.

```bash
arvadio docs streaming
arvadio docs threads
arvadio docs generative-ui
arvadio docs errors
```

The first command opens the streaming guide. The next two are shortcuts for chat history and interactive responses. If browser access is unavailable, use `arvadio docs --export guide.md` with a new filename.

## Review display instructions

In Arvadio 0.11.1, start your app with `arvadio run app.py`. If your app enables generative UI, read the recommendation printed below the UI settings. The text uses the registered tool schema. It omits unregistered media and restricted types. A specific request can offer fewer tools because of the user's permissions, selected schema or browser capabilities.

To review the standard catalog without importing your app, starting a server or contacting a model, use one of these commands.

```bash
arvadio prompt components
arvadio prompt full
```

Use [components](https://arvadio.github.io/interactive/#components-mode) for a form or chart. Choose [full](https://arvadio.github.io/interactive/#full-mode) when a sandboxed application is appropriate. If you registered custom types, use your own startup output instead of the standard catalog. Review the text and include the desired guidance in your agent's existing system prompt. Running the command only prints text. It does not configure a provider or add tools to a compiled graph.

---

# Interactive component reference

Source: https://arvadio.github.io/components/

Understand every Arvadio UI type, model tool arguments, client rendering, editable fields, formulas, charts, media, actions and validation limits.

Arvadio renders a validated tree of data. The model selects a tool and proposes values. Python checks the tree. The React client chooses a built-in renderer. Your app supplies any business operations.

## Start with one model

Install a [provider integration](https://arvadio.github.io/providers/) and select a tool-capable model in CHAT_MODEL. A direct chat model needs one UI setting.

**app.py**

```python
from os import environ
from langchain.chat_models import init_chat_model
import arvadio

model = init_chat_model(environ["CHAT_MODEL"])
arvadio.serve(model, generative_ui="components", suggestions=[
    "Create a loan calculator for $100,000 at 5% over 15 years",
    "Chart orders for Mon 12, Tue 18, Wed 15",
    "Make a form with a required project name",
])
```

Run `arvadio run app.py`. The suggestions are prompts, so the model may choose text. For a deterministic chart, run [Pulse](https://github.com/arvadio/arvadio/blob/main/examples/conversations/pulse.py) from the [example ZIP](https://arvadio.github.io/conversations.zip). For a graph, wrap the model before compilation and return the full AIMessage as shown in [the graph guide](https://arvadio.github.io/first-graph/#interactive-tools).

## What the model sees

The client advertises a protocol version and supported components. The server intersects them with configured assets, mode and policy. In components mode a direct model uses a local English intent filter to decide when to offer UI tools. A graph wrapper binds inside a served invocation. A plain text-only client cannot request controls. In full mode, a compatible isolated client can also use the motion and [custom app tools](https://arvadio.github.io/interactive/#custom-apps).

The following examples are arguments to render_ui. Arvadio **0.11.1** fills in an omitted root schema_version with 1.0. In the published **0.10.1** release include `"schema_version": "1.0"` inside spec. Explicit incompatible versions fail validation. Persisted events and manually submitted state still require the protocol version.

```json
{"spec":{"id":"mortgage","type":"loan_calculator","props":{"principal":100000,"annual_interest_percent":5,"tenure_years":15,"currency":"USD"}}}
```

The client creates editable keys mortgage_amount, mortgage_rate and mortgage_years. It recalculates payments locally. A zero rate divides principal by the number of months. The example excludes taxes, fees and insurance.

## Containers and actions

| Type | How to use it | What happens |
| --- | --- | --- |
| `row` | Place related KPIs in children | Groups items horizontally where space permits |
| `column` | Put a chart above its data | Preserves the vertical order of children |
| `grid` | Provide repeated cards | Arranges children in a responsive grid |
| `card` | Combine a heading and a few fields | Visually groups a single topic |
| `tabs` | Give each child a distinct label | Switches the visible section locally |
| `form` | Set root props.action to submit | Groups editable children and requests confirmation |
| `button` | Use as the root with action submit | Exposes the confirmation action without a separate field layout |

Only the root can declare an action. A display tool is not a business tool. A confirmed form supplies data for a new turn. Your workflow must validate the proposed operation and check permissions before acting.

```json
{"spec":{"id":"brief","type":"form","props":{"label":"Project brief","action":"submit"},"children":[{"id":"project","type":"input","props":{"label":"Project name","required":true}},{"id":"due","type":"date","props":{"label":"Target date"}}]}}
```

## Inputs and local calculations

| Type | Key properties | Example and behavior |
| --- | --- | --- |
| `number` | value, min, max, step | Enter a quantity. Values outside the bounds fail validation. |
| `slider` | Same numeric properties | Drag an annual rate. Use a positive step. |
| `select` | options and value | Supply up to 40 choices. A selected string must appear in options. |
| `checkbox` | Boolean value | Use its ID in another component's visible_if property. |
| `input` | String value | Collect a short answer. Mark required for submission checks. |
| `date` | ISO date string | Use 2026-06-15. The server parses nonempty dates. |
| `document` | String value | Edit a longer draft. Saved text belongs to the component state. |
| `loan_calculator` | principal, annual_interest_percent, tenure_years, currency | Defaults to 100000, 5, 10 and USD. Use a positive principal, 0–100 percent and 1–100 years. |
| `kpi` | value, unit or expression | Show one result with a label and optional unit. |
| `math` | expression | Evaluate a numeric expression using the same calculation path as a KPI. |

Expressions use postfix order. The following multiplies hours by 75. Changing 8 to 10 moves the result from 600 to 750 without a model round trip.

```json
{"spec":{"id":"estimate","type":"column","children":[{"id":"hours","type":"slider","props":{"label":"Hours","value":8,"min":1,"max":40}},{"id":"cost","type":"kpi","props":{"label":"Estimate","unit":"USD","expression":["hours",75,"multiply"]}}]}}
```

Each token pushes a number, reads a numeric field or consumes operands. Binary operations are add, subtract, multiply, divide, power, min and max. Unary operations are sqrt, sin and cos. Exactly one value must remain. Identifiers must be unique and cannot shadow operators. Use bind to reference an existing field. An unknown binding fails validation.

## Charts and structured content

| Type | Data contract | Rendering |
| --- | --- | --- |
| `chart` | Nonempty data, xKey and numeric yKey | Use bar, line, area, scatter, pie, histogram, heatmap or candlestick. |
| `table` | Array of records | Search rows, sort a column or inspect the data behind a chart. At most 24 distinct column names. |
| `map` | Each record needs numeric lat and lon | Plots coordinates and displays a table. Latitude must be within 90 degrees and longitude within 180. |
| `timeline` | Ordered data records | Each row becomes a list item with values in record order. |
| `diagram` | Ordered data records | Displays a sequence of labeled steps. Supply data instead of diagram source code. |
| `heading` | text or label | Renders a section heading. |
| `text` | text or label | Displays regular text. |
| `product` | text or label | Displays product copy. Compose a card with other controls for richer details. |
| `code` | text | Displays preformatted code without executing it. |

```json
{"spec":{"id":"orders","type":"chart","props":{"label":"Daily orders","kind":"area","xKey":"day","yKey":"count","data":[{"day":"Mon","count":12},{"day":"Tue","count":18},{"day":"Wed","count":15}]}}}
```

A histogram groups numeric observations. Heatmaps additionally require numeric intensity. Candlesticks need low, high and open with both open and the closing y value inside that range. Use numbers such as 1200 instead of formatted strings like "$1,200". Inspect [Plot.tsx](https://github.com/arvadio/arvadio/blob/main/web/src/Plot.tsx) for axis and series construction.

## Media and motion

Configure `assets={"manual": "/docs/manual.pdf"}` in serve and make that same-origin route available to your client. Registration maps names to URLs. It does not copy files. Use the identifier in props.asset. A model cannot register its own URL.

| Type | Source | Behavior |
| --- | --- | --- |
| `image` | PNG, JPG or WebP asset | Lazy-loaded image with label as alternative text |
| `audio` | MP3 or WAV asset | Native playback controls |
| `video` | MP4 asset | Video player |
| `pdf` | PDF asset | Opens a registered document. For user uploads use [file_mapper](https://arvadio.github.io/langchain/uploads/). |
| `custom_app` | create_custom_app in full mode | Root only. Nonempty label and html. [Preview lifecycle and limits](https://arvadio.github.io/interactive/#custom-apps). |
| `motion_app` | create_mini_app tool in full mode | Animates a point along 2–60 coordinate pairs from 0 to 100, over more than 0.2 and at most 15 seconds. No generated scripts. |

## From validation to persistence

1. [model.py](https://github.com/arvadio/arvadio/blob/main/src/arvadio/_ui/model.py) takes one display call and builds a root. Keep IDs stable. Names start with a letter and contain at most 48 letters, digits, underscores or hyphens.
2. [schema.py](https://github.com/arvadio/arvadio/blob/main/src/arvadio/_ui/schema.py) rejects unknown properties and non-finite numbers. Limits include 32,768 serialized bytes, 48 nodes, root depth zero through depth five, 16 children per parent, 48 editable fields and 300 data rows per node.
3. The worker associates the validated tree with a message index and revision zero. [Interactive.tsx](https://github.com/arvadio/arvadio/blob/main/web/src/Interactive.tsx) dispatches each node to its renderer. Editing a field changes local state first.
4. PUT /api/ui carries message_id, component_id, revision, schema_version and payload. The server checks ownership and policy, parses the tree again, validates up to 12,000 serialized state bytes and increments revision. A stale revision gives 409. Reload before reapplying your edit.
5. A confirmed submit uses POST /api/run and a request key. The server verifies the action before constructing a new prompt beginning with Submitted form. This differs from resuming a LangGraph interrupt, which uses a pending interrupt ID.

If a widget becomes text, follow [the diagnostic walkthrough](https://arvadio.github.io/diagnostics/). For transport integrations see the [component schema](https://arvadio.github.io/ui-component-v1.json), [state schema](https://arvadio.github.io/ui-state-v1.json) and [action schema](https://arvadio.github.io/ui-action-v1.json).

---

# Playground configuration

Source: https://arvadio.github.io/configuration/

Choose which settings belong in Python, which belong to the launcher and which change the workflow.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](https://arvadio.github.io/installation/). This example runs locally without a provider account.

**app.py**

```python
import arvadio

def lookup(order):
    status = {"A104": "Packed", "B225": "In transit"}
    return status.get(order.strip().upper(), "Order not found.")

arvadio.serve(
    lookup, title="Fulfillment", suggestions=["A104", "B225"],
    stream=False, threads=True, max_chars=100,
)
```

```bash
arvadio run app.py --no-share
```

## Check the result

Choose **B225**. Expect **In transit**. Change the title and restart. The lookup code and returned value stay the same.

## How it works

The launcher imports your file and resolves server options. Arvadio validates the application configuration before creating routes. The client reads public values such as the title and suggestions. Server-side limits still apply when another client makes a request.

| Goal | Options | Guide |
|---|---|---|
| Choose visible text | `stream`, `stream_nodes` | [Streaming](https://arvadio.github.io/streaming/) |
| Reopen chats | `threads`, `history`, `db`, `storage` | [Persistence](https://arvadio.github.io/persistence/) |
| Adapt a graph | `input_mapper`, `output_mapper`, `file_mapper` | [Python options](https://arvadio.github.io/api-internals/) |
| Add views | `generative_ui`, `components`, `assets` | [Display tools](https://arvadio.github.io/interactive/) |

## If it fails

For an unexpected keyword error, run `python -c "import arvadio; print(arvadio.__version__, arvadio.__file__)"` in the launch environment. Compare the installed release with the reference below.

## Next steps

[All settings and defaults](https://arvadio.github.io/api-internals/) · [Release signature](https://arvadio.github.io/releases/0.11.1/signatures.md) · [CLI flags](https://arvadio.github.io/cli/)

---

# Developer Inspector

Source: https://arvadio.github.io/debugging/

Trace a timeout with a controlled example before debugging a real provider.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](https://arvadio.github.io/installation/). This example runs locally without a provider account.

**app.py**

```python
import arvadio

def lookup(sku):
    if sku.strip() == "timeout":
        raise TimeoutError("Simulated inventory timeout")
    return "Inventory service reachable"

arvadio.serve(lookup, debug=True, host="127.0.0.1")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send **timeout**, then **T12**. Compare the failed turn with the successful one. Record the run ID and NET01 on the failure. The second request should return **Inventory service reachable**.

## How it works

Arvadio separates the short user-facing hint from local diagnostics. In Arvadio 0.11.1 open **Developer trace** to inspect the selected execution. The STREAM entry reports text timing at the server. Model usage can be unavailable for a Python function. A zero chunk count alone does not identify a provider fault.

## If it fails

Keep debug sessions on loopback. If the trace is unavailable check the installed version, debug flag and browser ownership. Production and shared environments may restrict access. Never put credentials into an error reproduction.

## Next steps

[Export a safe report](https://arvadio.github.io/debugging/reports/) · [Provider diagnostics](https://arvadio.github.io/diagnostics/) · [Errors by code](https://arvadio.github.io/errors/)

---

# Streaming and history failures

Source: https://arvadio.github.io/debugging/streaming-history/

Compare terminal and browser answers using the same input history and observe where output diverges.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](https://arvadio.github.io/installation/). This example runs locally without a provider account.

**app.py**

```python
import arvadio
from langchain_core.messages import AIMessage
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.checkpoint.memory import InMemorySaver

def count(state):
    turns = sum(m.type == "human" for m in state["messages"])
    return {"messages": [AIMessage(content=f"Question {turns}")]}

builder = StateGraph(MessagesState)
builder.add_node("count", count)
builder.add_edge(START, "count")
app = builder.compile(checkpointer=InMemorySaver())
arvadio.serve(app, history="browser", stream=True)
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send **Hello**, then **What changed?** in the same chat. Expect **Question 2**. Start a new chat and send only **What changed?**. Expect **Question 1**. Same final input, different state.

## How it works

A terminal loop with a hardcoded thread ID may carry a greeting or earlier instructions. Browser conversations can use different IDs. For parity use isolated copies of one checkpoint, the same model settings and identical messages in order. Record the native chunks, graph final value, SSE events and browser text independently.

## If it fails

If the final state is complete but the browser text is short, inspect SSE reconnects and proxy buffering. If the model stopped early, inspect its finish reason. Preserve the original credentials and prompts privately. Never assume an unexpected answer proves injection.

## Next steps

[Streaming](https://arvadio.github.io/streaming/) · [SQLite history](https://arvadio.github.io/chat-history/)

---

# Debug a failed model or tool call

Source: https://arvadio.github.io/diagnostics/

Reproduce a Groq tool rejection, read sanitized Arvadio diagnostics, distinguish a UI fallback from a fatal failure, and check streaming and SQLite history.

Start with the result the person saw. A completed answer with a **UI01** warning means the display path encountered a problem. A failed run means the workflow still needs attention. A short answer with a length warning points to the model’s output budget.

The nested provider error handling, automatic display schema version and additional debug fields on this page are in **Arvadio 0.11.1**. The PyPI 0.10.1 implementation predates these fixes. Check the actual environment before comparing results.

```bash
uv run python -c "import arvadio; print(arvadio.__version__, arvadio.__file__)"
uv pip show arvadio langchain-core langchain-groq langgraph groq
```

To try the release in an isolated test project, install with one of these commands. Recheck your lockfile before adopting it in a team project.

```bash
uv add "arvadio[sqlite]==0.11.1"
```

```bash
python -m pip install "arvadio[sqlite]==0.11.1"
```

## Follow a failure without a provider

**app.py**

```python
import arvadio

def inventory(message: str):
    if message == "timeout":
        raise TimeoutError("Upstream request timed out")
    if message == "format":
        try:
            int("unavailable")
        except ValueError as cause:
            raise RuntimeError("Invalid upstream value") from cause
    return "The stock check completed."

arvadio.serve(inventory, title="Stock check",
              suggestions=["timeout", "format", "retry"])
```

1. Run `arvadio run app.py --no-share --debug`. Choose **timeout**. Find NET01 and the same ten-character run ID in Activity and the terminal.
2. Choose **format**. Inspect Developer details. The outer error describes the operation. The inner error shows where conversion failed. Find the first frame in your own file. Correct the parser or missing-value handling there.
3. Choose **retry**. A later successful turn uses a new execution ID. Compare it to the failed one before correlating logs.

The framework catches run failures at the worker boundary. A startup failure has a file and line instead of a run ID. A request rejected before admission has no execution yet. A browser transport issue can occur after a successful worker completion. Check the [run lifecycle](https://arvadio.github.io/runtime/) before replaying a side effect.

## Reproduce the Groq calculator case

Install langchain-groq and provide GROQ_API_KEY in the server environment. Use a private development database. Save the following as main.py.

```python
import sqlite3
import arvadio
from langchain_groq import ChatGroq
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, END, MessagesState, StateGraph

llm = ChatGroq(model="openai/gpt-oss-20b", max_retries=0)
model = arvadio.ui(llm)

def chat(state: MessagesState):
    answer = model.invoke(state["messages"])
    return {"messages": [answer]}

conn = sqlite3.connect("chatbot.db", check_same_thread=False)
builder = StateGraph(MessagesState)
builder.add_node("chat", chat)
builder.add_edge(START, "chat")
builder.add_edge("chat", END)
app = builder.compile(checkpointer=SqliteSaver(conn))
```

Replace the earlier app.py with this launcher. Start it with the same private command.

```python
import arvadio
from main import app

arvadio.serve(app, title="My Chatbot", stream=True, threads=True,
              generative_ui="components")
```

Ask **“Create an interactive loan calculator for $100,000 at 5% interest over 15 years.”** A model can choose text. With a valid calculator response you should see editable inputs and a monthly payment of about $790.79. Edit the term and reload. Then ask another question in the same conversation.

### Why the original request could fail

The original model-facing schema required a protocol field. A provider could reject an otherwise useful call before Arvadio saw it. On main, the model supplies a root ID and type. The renderer copies the spec and adds schema_version 1.0 only when absent. Explicit unsupported versions, invalid identifiers and bad properties still fail. The versioned [wire schema](https://arvadio.github.io/ui-component-v1.json) remains strict.

Groq can open a successful HTTP stream and send an error event later. The SDK may attach a 400 status and tool_use_failed code inside the exception body. [feedback.py](https://github.com/arvadio/arvadio/blob/main/src/arvadio/feedback.py) checks the exception, response and structured body. A safe example of the resulting warning is shown below.

```text
UI01 · Run be72577299 · UI fallback · APIError HTTP 400 · tool_use_failed · render_ui · /spec/schema_version missing required field
```

| What happened | What Arvadio does | What to inspect |
| --- | --- | --- |
| Provider rejects a display call before any text | On 0.11.0, the managed path can request one plain answer. 0.11.1 requires explicit retry consent | Check vendor support and the model-facing schema |
| Provider rejects after emitting text | Keep existing text and skip a second answer | Check whether the text is complete before using it |
| The model returns text plus an invalid component | Keep the usable answer and report validation | Check the first field path, types and allowed components |
| The text retry also fails | Surface the failing execution and its cause | Inspect the final error as well as the preceding UI warning |
| User-bound tool call raises inside an arbitrary node | Propagate the node failure | Move the final display call into the managed wrapper if appropriate |
| Login, quota or transport problem | Handle as a service failure | Check MODEL01, MODEL02 or NET01 |
| A separate visualization model fails | Preserve the completed primary response | Inspect UI01 before changing the graph |

**Arvadio 0.11.1.** A provider rejection without usable text normally ends that model call. Use `generative_ui=arvadio.Display(mode="components", retry_without_ui=True)` only if an additional request is acceptable. The retry uses the same messages. A binding with business tools or a forced tool choice is ineligible. [Review the migration details](https://arvadio.github.io/interactive/#recovery-and-migration).

The retry bound applies to Arvadio's managed display retry. Your SDK, graph and HTTP client may each have separate retry settings. Confirm those before estimating costs.

### Why a widget can disappear

Check each boundary in order. Use sample data in local debug mode.

1. **Mode.** Confirm the process loaded the intended module. For a compatible client, the debug log identifies the bound model, mode and number of offered types. If the mode is off, a plain model invocation is expected.
2. **Model.** Check whether a display call was returned. A text response with zero calls is different from a rejected call. A finish reason of length means the provider stopped at its output budget. Increasing that budget cannot supply an omitted protocol field reliably.
3. **State.** Return an AIMessage. A string parser or returning only content loses the tool metadata. In a managed successful result, the wrapper moves display calls into response_metadata under arvadio_ui and clears pending display tool calls. An empty list means no usable widget was selected. Metadata can be absent when the wrapper took a plain path.
4. **Persistence.** Use the same thread ID and saver. Read the latest snapshot and inspect counts, without printing the conversation. The sidebar index and the graph checkpoint are separate.
5. **Delivery.** Inspect the completed chat snapshot for surfaces. The renderer checks component support and permissions again. A text-only client receives the text fallback. A graph UI result is normally finalized after the node returns.

```python
def inspect_last(app, thread_id):
    config = {"configurable": {"thread_id": thread_id}}
    state = app.get_state(config)
    messages = state.values.get("messages", [])
    if not messages:
        return {"messages": 0}
    last = messages[-1]
    meta = getattr(last, "response_metadata", {})
    return {
        "calls": len(getattr(last, "tool_calls", [])),
        "has_ui_metadata": "arvadio_ui" in meta,
        "widgets": len(meta.get("arvadio_ui") or []),
        "finish": meta.get("finish_reason"),
    }
```

### Compare the paths

Use a fresh thread for each trial. Vary one setting at a time. Keep the same question and record the installed versions.

- Direct model: pass llm to serve. Compiled graph: use the wrapper in the node. This separates binding from message persistence.
- Server stream: change stream on serve. This controls publication of partial text.
- Provider stream: change streaming on ChatGroq. LangChain callbacks can also request streaming. Inspect the SDK request in a local test double to verify which path actually ran.
- Offline verification in a checkout: run `python -m pytest tests/test_ui_tools.py tests/test_agent_sdks.py -k "groq or sqlite_version or nested_stream"` after installing development dependencies and langchain-groq.
- Optional live verification: run `python scripts/groq_smoke.py` in the checkout. This sends one synthetic calculator question to Groq and can incur provider charges. The script uses a temporary SQLite saver and distinguishes a calculator from a text-only answer.

## What a developer can see

Normal Activity labels and terminal summaries identify the stage, exception class, code and run when a run exists. For local debug, Developer details shows a filtered exception chain with stack locations. A recovered UI error can be inspected under Developer trace for the current run on the same process. Request identifiers appear only when they match a recognized format. The public summary excludes raw request bodies, generations and stack frames.

Debug messages keep selected diagnostic words and mask other content. Expect some vendor wording to be omitted. This protects prompts that appear inside errors. Third-party SDK logs are independent. Avoid enabling raw request logging with customer data. A hosted service should keep debug off. For a bug report attach the smallest synthetic reproduction, versions, stage, code and whether a text response had begun.

---

# Error reference

Source: https://arvadio.github.io/errors/

Match a failed chat to its server log and resolve provider, graph, database and tool failures.

[Follow a real provider failure through Activity, the terminal and checkpoint state](https://arvadio.github.io/diagnostics/)

A failed reply includes a short run ID. Find that same ID in the server terminal to identify the failed turn. Open the help link in the response to jump to its error code.

## Reproduce an error locally

This example uses no external service. Send `timeout` to simulate an unreachable dependency, then send `status` to verify recovery.

**app.py**

```python
import arvadio

def check(prompt):
    if prompt.strip().lower() == "timeout":
        raise TimeoutError("Simulated timeout")
    return "The service is reachable."

arvadio.serve(check, title="Diagnostics")
```

**pip environment**

```bash
arvadio run app.py --no-share --debug
```

**uv environment**

```bash
uv run arvadio run app.py --no-share --debug
```

The **NET01** message includes a run ID and a suggested action. Expand Developer details to see where the exception occurred. Debug output omits exception bodies and source lines. File names and function names can still reveal implementation details. Use this switch only on a private machine.

## Startup

| Symptom | First check |
| --- | --- |
| No matching distribution | Follow [current installation instructions](https://arvadio.github.io/installation/) and check the Python version. |
| Missing module | Install the named package in the environment running the CLI. Import names and package names can differ. |
| Port in use | Stop your previous process or run `arvadio run app.py --no-share --port 8700`. |
| App file failed to load | Check the reported file and line. Verify the environment variables used by main.py. |
| Personal history requires loopback | Run on 127.0.0.1. Omit personal history on a shared server. |

## MODEL01

<!-- messages:start -->
**Messages in Arvadio 0.11.1**

- `The model service rejected the API key. Check the key in your server environment and restart the app.`
- `The service denied access. Check that your account can use the selected model or tool.`
<!-- messages:end -->

**Access rejected.** Confirm that the server process can read the intended provider configuration and that the account has access to this model. Restart the process after changing environment variables. Never paste credentials into chat or a bug report.

## MODEL02

<!-- messages:start -->
**Messages in Arvadio 0.11.1**

- `The service reached a request or usage limit. Wait a moment and check your account quota before trying again.`
<!-- messages:end -->

**Request limit reached.** The provider may be throttling requests or enforcing a billing quota. Check the provider console and wait for the limit to reset. For a local Arvadio submission limit, review `requests_per_minute` and `max_active` instead.

## MODEL03

<!-- messages:start -->
**Messages in Arvadio 0.11.1**

- `The service couldn’t find the requested resource. Check the model name and service URL.`
<!-- messages:end -->

**Resource unavailable.** Verify the model ID, endpoint, deployment name and provider region. Test the model directly with the [provider guide](https://arvadio.github.io/providers/).

## MODEL04

<!-- messages:start -->
**Messages in Arvadio 0.11.1**

- `The model rejected its input. Check the context length, tool definitions and accepted message types.`
- `The provider rejected a tool call. Check the tool schema and wrap the final chat model with arvadio.ui(model).`
<!-- messages:end -->

**Input rejected.** Check context length, request size and model support for tools or response schemas. Retry with a short plain-text question and no attachment to narrow down the cause.

## NET01

<!-- messages:start -->
**Messages in Arvadio 0.11.1**

- `The service didn’t respond. Check your connection and the service status before trying again.`
- `The service is temporarily unavailable. Check its status and try again later.`
<!-- messages:end -->

**Connection failed or service unavailable.** An upstream request timed out or the service returned a server error. Check service health and the server’s connectivity. If the browser disconnected during a run, reload the conversation before submitting another request.

## GRAPH01

<!-- messages:start -->
**Messages in Arvadio 0.11.1**

- `The graph reached its step limit. Check the loop’s exit condition and how the last node updates state.`
<!-- messages:end -->

**Graph step limit reached.** Inspect your loop’s conditional edge and its exit state. Confirm each iteration makes progress. Increasing the recursion limit alone can increase costs.

## GRAPH02

<!-- messages:start -->
**Messages in Arvadio 0.11.1**

- `A graph node returned an invalid state update. Check its return keys and add a reducer for fields written by parallel nodes.`
<!-- messages:end -->

**Invalid state update.** Confirm your nodes return state updates with valid keys. When parallel nodes write to the same channel, define a reducer or use separate keys. See [parallel checks](https://arvadio.github.io/langgraph/routing/).

## DATA01

<!-- messages:start -->
**Messages in Arvadio 0.11.1**

- `Check the response schema. Return an assistant message from the graph or map the runnable’s completed result to text.`
<!-- messages:end -->

**The result could not be displayed.** Compare your parser schema with the actual model response. Use `output_mapper` for a completed runnable result or `history_mapper` for a graph. Check that the final public row contains assistant text. See [structured output](https://arvadio.github.io/langchain/structured-output/).

## TOOL01

**A tool failed.** Inspect its name in Activity. Check the input schema and service permissions. Before resuming a tool that writes to an external system, verify whether the operation already took effect.

## DB01

<!-- messages:start -->
**Messages in Arvadio 0.11.1**

- `Another process is using the database. Finish any open database edits, then try again.`
- `Arvadio can’t open the chat folder. Make sure your account can read and write the folder containing the database.`
- `Arvadio can’t write to the database. Check the file location and make sure the folder is writable.`
- `Arvadio couldn’t read or save chat history. Check the database path and folder permissions before trying again.`
- `Database operation failed. Check connectivity, permissions and the checkpointer configuration.`
- `SQLite can’t read this database. Keep the file, check its path and restore a verified backup if needed.`
- `SQLite won’t let the chat run in a background thread. In main.py, pass check_same_thread=False to sqlite3.connect() and restart the app.`
- `There’s no space left to save this chat. Free up disk space and try again.`
<!-- messages:end -->

**Chat storage is unavailable.** Verify the database path, free disk space and directory permissions. For SQLite, close outstanding write transactions. Use a worker-compatible connection with `check_same_thread=False`. Preserve the original database and index when diagnosing corruption.

## CFG01

**Startup configuration failed.** Read the filename and configuration hint. If `db=conn` conflicts with `--host 0.0.0.0`, follow [private LAN migration](https://arvadio.github.io/chat-history/#private-lan). An unexpected `generative_ui` keyword usually means you installed 0.9.0. Check `arvadio --version` and [upgrade to 0.10.0](https://arvadio.github.io/first-graph/#interactive-tools).

## UI01

In Arvadio 0.11.1, **Application rejected display data** means your [display verifier](https://arvadio.github.io/interactive/#verify-display-data-against-a-trusted-source) did not return True. **Application verification failed** means it raised an exception. Compare the proposed records with the authorized source and test the callback in isolation. Keep sensitive records out of logs.

**The model could not produce a usable widget.** Activity shows the exception class, provider status or validation location when available. A Groq `tool_use_failed` response can indicate incorrect arguments. Check the model's tool support, spelling of component types and the [component schema](https://arvadio.github.io/ui-component-v1.json). Keep a plain-text answer in the prompt. On a direct model or with `invoke_ui`, Arvadio keeps valid text, or tries once without UI tools when no answer was returned. A second failure surfaces as a model or runtime error. A separate rendering model never replaces a successful graph reply.

For an exception raised inside a manually bound graph, Arvadio cannot retry arbitrary nodes safely. Use [the model helper](https://arvadio.github.io/first-graph/#interactive-tools) for recovery at the call site. Local debug logs include stack locations and omit raw provider bodies, credentials and tool inputs.

## RUN01

<!-- messages:start -->
**Messages in Arvadio 0.11.1**

- `A calculation divided by zero. Check empty totals and denominators before computing ratios.`
- `Check the failing function’s argument types, required fields and return value. Use local debug mode to find the source line.`
- `Check the last step in Activity. Run the same input directly against your workflow to isolate the failing step.`
<!-- messages:end -->

**Workflow execution failed.** Use the file location from local debug mode. Reproduce the input against the underlying graph or runnable. Compare that result with the expected public output.

## Report a reproducible problem

Include the error code, run ID, Arvadio and Python versions, and a small example with invented data. Remove prompts, keys, connection strings and private documents before sharing logs. See [troubleshooting](https://arvadio.github.io/troubleshooting/) for missing history and interrupted replies.

## Three examples to try

1. A launch fails before a URL appears. Check the configuration and filename first.
2. A chat fails after submission. Match its run ID to Activity before changing the model.
3. A chart becomes text. Check UI01 and the provider’s tool support before retrying the same request.

<span id="inspect-a-run-locally-on-the-development-branch"></span>

## Inspect a run locally

Run `arvadio run examples/interactive.py --debug --no-share` from a checkout. Send **Sales dashboard**. Open **Developer trace** and filter by a step name or status. The drawer shows the latest execution, measured timing, available token counts, display permissions and storage configuration. If the model omits usage, the drawer reports it as unavailable. Counts can be partial when several calls use different providers.

Open **Check a display specification** and select **Validate only**. In the sample chart change the number `4` to the string `"four"`. Look for the row path `spec.props.data[0]`. Restore a numeric value and check again. This calls `POST /api/validate-display?id=…` for your own conversation. It validates a normalized v1 tree against the allowed built-in components. It never invokes the model, runs a business tool, executes a preview or saves the edited JSON.

Open **Shareable report** and review its contents before downloading. The report excludes message bodies, labels, source locations and exception prose. It still contains the run identifier and available counts. Keep it private if those details are sensitive. Closing the drawer restores focus to the trigger.

Local trace diagnostics are held in a bounded process buffer. A restart, eviction or newer execution can remove these details. The local inspector requires SQLite metadata and loopback developer access. A production trace requires separate server authorization.

### UI03 when preparing a secondary display

A custom `Display.project` callback must return a complete string of 1 to 6,000 characters containing more than whitespace. Serialize approved records with `json.dumps`. A dictionary is invalid. If no records are approved for the current user, keep the primary text response and skip visualization. The warning explains when Arvadio skipped the optional model. A different UI03 warning indicates that the default prompt or answer excerpt was truncated. [Control the data sent to the second model](https://arvadio.github.io/interactive/#control-what-reaches-a-second-model).

## UI02

The Inspector records UI02 when the configured intent policy skips display tools. With `intent="explicit"`, prefix a visualization request with `/ui `. If a custom policy returns false, inspect its decision for the exact user request. A text response to an ordinary question is expected. [Review the available tools](https://arvadio.github.io/interactive/#components-mode).

## UI03

Use the [projection checks](#ui03-when-preparing-a-secondary-display) to distinguish invalid input from a truncated excerpt. A separate display model must receive only approved data.

## Searching a traceback

Open Search and choose **Paste an error or traceback**. Remove credentials first. The lookup runs in your browser. It matches known error codes, tool names and message fragments. The spelling option expands likely matches. If the result is ambiguous, compare the last exception, failing operation, installed version and provider before changing configuration.

For example, `tool_use_failed`, `render_ui` and `/spec/schema_version` together point to [UI validation](#ui01). Inspect the exact schema sent and the returned arguments. The local Groq SDK regression simulates a provider rejection. It does not establish which hosted model versions reject the schema. HTTP 400 alone cannot identify this failure.

A service response of 401 or 403 can indicate [access problems](#model01), while 429 may indicate [rate limiting](#model02). For timeouts and 5xx responses, check [connectivity](#net01) and confirm whether a business action already ran before retrying. A browser receiving 403 from Arvadio itself needs a separate check of its session and origin.

---

# Project examples

Source: https://arvadio.github.io/examples/

Run three Python projects with LangGraph and Arvadio. Look up orders, pause for refund approval and explore revenue with a filterable chart.

## Customer support · Review a duplicate charge

[Build the local support desk](https://arvadio.github.io/support-desk/) and enter “a $12 refund for duplicate shipping on order A104”. The graph waits for a decision. Choose **Reject** and submit to see **Declined**. Try the same request again and restart the server before deciding to test checkpoint recovery.

![Order review paused for an approval in the local SQLite example](https://arvadio.github.io/review-chat.png)

## Meridian · Interactive finance workspace

[Download the two-file LangGraph example](https://arvadio.github.io/meridian.zip) and [follow the walkthrough](https://arvadio.github.io/meridian/). Try a revenue chart, a loan payment or an investment projection. All three work with sample data offline.

![Filtering a year of revenue to December](https://arvadio.github.io/meridian.gif)

## Dispatch · Order tracking

A support team needs a reliable answer to “Where is my order?” This workflow looks up an ID in a catalog and returns the recorded status. No model account is required.

Pick an ID below. This browser preview uses fixed sample records. Choose **Z999** to see how a missing order is handled.



The preview above uses local sample records. Here is the same catalog in the running Python app.

![Dispatch answering questions about A104, B225 and C310](https://arvadio.github.io/dispatch-chat.png)

[Download both Python files and setup instructions](https://arvadio.github.io/dispatch.zip)

## 1. Build the LangGraph workflow

After [installation](https://arvadio.github.io/installation/), create a directory containing these two files. The lookup node extracts an ID, checks for a match and returns a single assistant message.

**main.py**

```python
"""Read-only tracking workflow with a small local shipment catalog."""
import re

from langgraph.graph import START, MessagesState, StateGraph

SHIPMENTS = {
    "A104": ("Packed", "Awaiting carrier pickup"),
    "B225": ("In transit", "Arrived at the regional hub"),
    "C310": ("Delivered", "Signed for at reception"),
}


def lookup(state: MessagesState):
    question = state["messages"][-1].text.upper()
    match = re.search(r"\b[A-Z][0-9]{3}\b", question)
    if not match:
        answer = "Enter the four-character order ID, for example A104."
    elif match[0] not in SHIPMENTS:
        answer = "No shipment found. Check the ID on the order receipt."
    else:
        status, note = SHIPMENTS[match[0]]
        answer = f"**{match[0]} · {status}**\n\n{note}."
    return {"messages": [("assistant", answer)]}


builder = StateGraph(MessagesState)
builder.add_node("lookup", lookup)
builder.add_edge(START, "lookup")
app = builder.compile()
```

## 2. Connect Arvadio

Import the compiled graph. Set the page title, starter prompts and composer placeholder here. You can change them without changing the lookup.

**app.py**

```python
import arvadio
from main import app

arvadio.serve(
    app,
    title="Dispatch",
    description="Check a shipment using the order ID on your receipt.",
    placeholder="Where is my order?",
    suggestions=["Track A104", "Find B225", "Check C310"],
)
```

## 3. Run the project

**pip environment**

```bash
arvadio run app.py --no-share
```

**uv environment**

```bash
uv run arvadio run app.py --no-share
```

Ask **Where is B225?** and compare the answer to the preview. Try a missing ID and a message with no ID. The graph handles these cases separately.

## 4. Connect a real order service

Replace SHIPMENTS with a read-only repository method. Obtain customer identity from trusted authentication, restrict every query to that customer and return only fields approved for display. An order number alone cannot establish ownership. Test the missing-order and access-denied cases with the same public response.

## More projects


- [Support agent](https://arvadio.github.io/langchain/agents/): Use a tool-calling model to resolve shipping questions.
- [Policy assistant](https://arvadio.github.io/langchain/rag/): Split, index and retrieve a handbook before answering.
- [Shift handover](https://arvadio.github.io/memory/savers/): Keep a running checklist across server restarts.
- [Editorial review](https://arvadio.github.io/workflows/): Pause a draft and collect a human decision.
- [Incident updates](https://arvadio.github.io/streaming/): Stream only the public response from a writing node.
- [Batch inventory](https://arvadio.github.io/langgraph/send/): Dispatch work dynamically with LangGraph Send.

---

# Your first LangGraph app

Source: https://arvadio.github.io/first-graph/

Follow one message from START to END and return a reply.

Build a greeting in a new folder with [Arvadio installed](https://arvadio.github.io/installation/). This example works offline. A graph lets you choose which function runs next.

## 1. Draw the route

`START → greet → END`

**State** is the information the graph carries. **Nodes** are functions that read and update it. **Edges** connect those functions. Here the state contains a list of messages and there is just one node.

**main.py**

```python
from langchain_core.messages import AIMessage
from langgraph.graph import START, END, MessagesState, StateGraph

def greet(state: MessagesState):
    name = state["messages"][-1].content
    return {"messages": [AIMessage(content=f"Hello, {name}!")]}

builder = StateGraph(MessagesState)
builder.add_node("greet", greet)
builder.add_edge(START, "greet")
builder.add_edge("greet", END)
graph = builder.compile()

if __name__ == "__main__":
    result = graph.invoke({"messages": [("user", "Asha")]})
    print(result["messages"][-1].content)
```

Run `uv run python main.py`. Expect `Hello, Asha!`. The index `-1` selects the latest message. `MessagesState` merges the returned reply into the conversation. `compile()` turns the drawing into something you can run.

## 2. Send a message from the browser

**app.py**

```python
import arvadio
from main import graph

arvadio.serve(graph, title="Welcome", placeholder="Enter your name")
```

Run `uv run arvadio run app.py --no-share` (pip users can run `arvadio run app.py --no-share`). Enter `Mina`. Arvadio supplies the user message and displays `Hello, Mina!`.

## 3. Try a small change

Replace `Hello` with `Welcome` in the node, restart and try again. The interface stays the same. For a graph that remembers earlier turns, add a [checkpointer](https://arvadio.github.io/memory/savers/). For a graph that picks between paths, see [routing](https://arvadio.github.io/langgraph/routing/) and the [LangGraph quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart).

## Interactive tools

For Groq error handling and a complete SQLite example, see [model diagnostics](https://arvadio.github.io/diagnostics/). Version 0.11.1 makes text-only retries opt-in.

**Requires Arvadio 0.11.0 or newer.** Choose one upgrade command.

```bash
python -m pip install -U "arvadio==0.11.1"
```

```bash
uv add "arvadio==0.11.1"
```

Verify the environment that runs your app with `python -c "import arvadio; print(arvadio.__version__, arvadio.ui)"`. In a uv project, prefix this command with `uv run`. See the [source signatures](https://arvadio.github.io/signatures.md).

For a working offline example, run `arvadio run examples/graph_ui.py --no-share` in the [repository checkout](https://github.com/arvadio/arvadio). Choose **Loan calculator**, edit the term and reload. Send “Sales dashboard” in the same conversation to render a chart and filterable table.

### One model call inside the graph

Suppose your project exports a tool-capable LangChain chat model named `llm` from `models.py`. Wrap the model once and choose the mode only in serve. No separate `ui_model` is needed.

```python
import arvadio
from langgraph.graph import START, END, MessagesState, StateGraph
from langgraph.checkpoint.memory import InMemorySaver
from models import llm

model = arvadio.ui(llm)

def chat(state: MessagesState):
    answer = model.invoke(state["messages"])
    return {"messages": [answer]}

builder = StateGraph(MessagesState)
builder.add_node("chat", chat)
builder.add_edge(START, "chat")
builder.add_edge("chat", END)
app = builder.compile(checkpointer=InMemorySaver())
arvadio.serve(app, generative_ui="components")
```

Ask “Show a loan calculator for $12,000 at 5% over two years.” Change `generative_ui` to `"full"` for a motion example such as “Animate a point following a curved path.” Full mode includes components and a numeric motion tool plus [custom browser apps](https://arvadio.github.io/interactive/#custom-apps) on supported clients. Keep the default `"off"` for text-only apps. The in-memory saver loses state after shutdown.

`arvadio.ui` binds the permitted definitions and preserves a validated result in the returned AIMessage metadata. Return the entire message in state. Converting it to `answer.content` loses the widget. On the next turn the provider sees a normal assistant message with no outstanding display tool request. The server checks the component types again before emitting UI events. One valid answer takes one model call.

In 0.11.0 a rejected schema or malformed arguments can trigger one additional text-only call if no usable text exists. In 0.11.1 this requires explicit [retry consent](https://arvadio.github.io/interactive/#recovery-and-migration). The helper retries only the model. A completed graph or business action is never repeated for rendering. Open Activity for `UI01`. For debugging, run locally with `arvadio run app.py --debug --no-share`. See [UI fallback](https://arvadio.github.io/errors/#ui01).

### Example with ChatGroq

Install `langchain-groq`, set `GROQ_API_KEY` on the server and save this as `models.py` for the node above. Use a model with tool support that is available in your account.

```python
from langchain_groq import ChatGroq

llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0)
```

If the provider returns HTTP 400 with `tool_use_failed`, the helper can ask for text without the rejected schema. Authentication and rate-limit errors are reported separately. For a different provider, replace only the model construction.

### Bind tools yourself

Use the following forms when your node owns the prompt and tool routing.

```python
from arvadio import tools as arvadio_tools, get_tools
from langchain_core.messages import SystemMessage, ToolMessage

components_llm = llm.bind_tools(arvadio_tools)
full_llm = llm.bind_tools(get_tools(mode="full"))
# Existing project tools can share the same model call.
combined = llm.bind_tools([*my_tools, *get_tools()])
```

The exported list is the default components catalog. `get_tools` returns fresh definitions. When called inside a served node, it respects the active mode, client support and permissions. For per-request permissions, bind inside the node. A model bound at module import always sees its static definitions even if a particular client cannot render them.

Use a system message like this in the final response node.

```python
instruction = SystemMessage(content=(
    "Answer in concise plain text that makes sense on its own. "
    "For a useful chart, form or calculator call render_ui once. "
    "Use create_mini_app only for a numeric motion path when available. "
    "Use create_custom_app for bespoke HTML with inline scripts. Keep code out of chat text. "
    "Keep display calls separate from business tool calls."
))

def display(state: MessagesState):
    reply = components_llm.invoke([instruction, *state["messages"]])
    receipts = [
        ToolMessage(content="Display request received.", tool_call_id=call["id"])
        for call in reply.tool_calls
        if call["name"] in {"render_ui", "create_mini_app", "create_custom_app"}
    ]
    return {"messages": [reply, *receipts]}
```

Route this display node to END. Substitute `full_llm` for `components_llm` when serving with `generative_ui="full"`. Arvadio reads the last assistant message before the receipts. Each receipt pairs with its original call ID, so a saved chat can continue on providers that require tool results. Do not send these display calls to LangGraph's business ToolNode. If using `combined`, route business calls to their registered handlers and finish those steps before the display node. A receipt is never authorization to execute an action.

With manual binding, a provider can reject the request before your node returns anything. Use `arvadio.ui` in the final node for automatic recovery. For a LangChain pipeline, return the AIMessage directly from the last step, for example `chain = prompt | components_llm`. A string output parser discards tool calls.

## Three examples to try

1. Enter Asha to trace a greeting through the first graph.
2. In Meridian choose Show revenue trends. Keep the entire assistant message to display the chart.
3. With a tool-capable model and full mode ask for an animated point on a curve. If you see text, check client support and Activity.

---

# Custom display tools

Source: https://arvadio.github.io/generative-ui/custom-tools/

Inspect the display functions before combining them with business tools.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](https://arvadio.github.io/installation/). This example runs locally without a provider account.

**app.py**

```python
import arvadio

catalog = {mode: arvadio.get_tools(mode) for mode in ("off", "components", "full")}

def inspect_tools(mode):
    if mode not in ("off", "components", "full"):
        return "Choose off, components or full."
    names = [t["function"]["name"] for t in catalog[mode]]
    return ", ".join(names) or "No display tools"

arvadio.serve(inspect_tools, suggestions=["off", "components", "full"])
```

```bash
arvadio run app.py --no-share
```

## Check the result

Choose **off**. Expect **No display tools**. Components includes `render_ui`. Full also includes the app tools. No model call is required.

## How it works

The example builds its catalog at startup. Inside a live run, `get_tools()` respects the active mode, permissions and client capabilities. Do not reuse a global catalog to bypass those filters.

For explicit binding use `bound = llm.bind_tools([lookup_order, *arvadio.get_tools("components")])`, where lookup_order is a LangChain tool. Keep the definitions aligned with the server mode. These are display schemas. A business executor must handle only business calls.

## If it fails

Avoid name collisions. Do not force a tool choice on ordinary turns. If a provider rejects a schema inspect its support for nested objects and optional parameters. Prefer the graph wrapper when you want the server to choose available tools.

## Next steps

[Graph wrapper](https://arvadio.github.io/generative-ui/langgraph/) · [Custom components](https://arvadio.github.io/generative-ui/custom-components/)

---

# Debug a missing display

Source: https://arvadio.github.io/generative-ui/debugging/

Reproduce a rejected display without rerunning a production workflow.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](https://arvadio.github.io/installation/). This example runs locally without a provider account.

**app.py**

```python
import arvadio

def lookup(order):
    status = {"A104": "Packed", "B225": "In transit"}
    return status.get(order.strip().upper(), "Order not found.")

arvadio.serve(lookup, debug=True, generative_ui="components")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send **A104**. Expect **Packed**. This function cannot emit a model tool call. Enabling components alone cannot turn a string into a widget. In Arvadio 0.11.1 open the Inspector and use the display validator to try a valid chart and then a missing axis.

## How it works

Check four boundaries in order. Was the tool offered? Did the model call it? Did the server accept the arguments? Did the browser render the returned tree? UI01 can accompany a completed text turn. A provider rejecting the request before generation may leave no usable text.

## If it fails

Check the configured mode, supported client, provider response and field path. For a schema-valid view with wrong values, [verify display data](https://arvadio.github.io/interactive/#verify-display-data-against-a-trusted-source). Never repeat a graph with side effects just to obtain a chart.

## Next steps

[Error codes](https://arvadio.github.io/errors/) · [Developer Inspector](https://arvadio.github.io/debugging/)

---

# Use UI inside LangGraph

Source: https://arvadio.github.io/generative-ui/langgraph/

Bind display tools at the model call inside an existing graph and keep a single model invocation.

## Try it locally

If you have a tool-capable model called `llm` in `main.py`, keep it. Otherwise install `arvadio`, `langchain` and your [provider package](https://arvadio.github.io/providers/). Configure its credentials and set `CHAT_MODEL` to the provider and model ID, for example `openai:gpt-4.1-mini`. Model requests can incur charges.

**main.py**

```python
import os
from langchain.chat_models import init_chat_model

llm = init_chat_model(os.environ["CHAT_MODEL"])
```

Save the launcher alongside it.

**app.py**

```python
from main import llm
import arvadio
from langgraph.graph import START, MessagesState, StateGraph

model = arvadio.ui(llm)

def respond(state):
    return {"messages": [model.invoke(state["messages"])]}

graph = StateGraph(MessagesState)
graph.add_node("reply", respond)
graph.add_edge(START, "reply")
app = graph.compile()
arvadio.serve(app, generative_ui="components")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Ask for **a bar chart of Monday 2 and Tuesday 5**. Verify the labels and values. Check your model trace for a single invocation.

## How it works

The graph owns the model call. The wrapper can use the active display configuration at invocation time. Return the whole AIMessage so metadata survives the graph reducer. Extracting only content can discard a tool-only reply. To permit generated previews change the serve mode to `"full"`.

## If it fails

If a business ToolNode tries to execute a display call, separate the two kinds of call before routing. Preserve business calls and their matching results. Do not execute the entire graph again to obtain a view.

## Next steps

[Tool definitions](https://arvadio.github.io/generative-ui/custom-tools/) · [Diagnose a missing view](https://arvadio.github.io/generative-ui/debugging/)

---

# Build a finance dashboard with LangGraph

Source: https://arvadio.github.io/meridian/

Run an offline Python chat dashboard with an interactive revenue chart, a searchable table and two calculators. Then connect your own LangChain model.

Start with a question a finance team might ask at year end. Which month had the highest sales, and how much did revenue grow? Meridian uses twelve fixed records. You can check every result without buying model credits.

## Start with three rows

Install `pip install arvadio` or `uv add arvadio`. Save this file in your project.

**app.py**

```python
import arvadio

sales = {"Oct": 36600, "Nov": 38300, "Dec": 42800}

def lookup(message: str) -> str:
    month = message.strip().title()
    if month not in sales:
        return "Choose Oct, Nov or Dec."
    return f"{month} revenue was ${sales[month]:,}."

arvadio.serve(lookup, title="Meridian", suggestions=list(sales))
```

Run `arvadio run app.py` or `uv run arvadio run app.py`. Enter `dec` to see $42,800. Enter `Mar` to exercise the missing-data path. Returning zero for a missing record would understate revenue. This function answers with text only.

## Move from lookup to exploration

[Download Meridian](https://arvadio.github.io/meridian.zip), extract both Python files into the same folder and stop the previous server with Ctrl+C. From that folder run `arvadio run graph_ui.py` or `uv run arvadio run graph_ui.py`. Use Arvadio 0.11.1 or later.

![Meridian showing monthly revenue and filtering the table to December](https://arvadio.github.io/meridian.gif)

| Choose | Try this | Check the result |
| --- | --- | --- |
| Show revenue trends | Filter the table to Dec | The single row shows 42,800. Compare November at 38,300. The increase is 4,500 divided by 38,300, or 11.7%. |
| Loan calculator | Double the term while keeping principal and rate fixed | At a positive interest rate, monthly payments fall and total interest rises. |
| Investment calculator | Enter 1,000 and move the annual rate from 0% to 5% | Ten annual compounding periods turn 1,000 into about 1,629 before taxes and fees. |

## Follow one message through the code

1. In `graph_ui.py`, the suggestion sends its label to the chat node. LangGraph stores the conversation in memory until you stop the process.
2. In `interactive.py`, the demo model chooses a fixed example. Search for `values =` to find the monthly records. If you edit them, update the fixed summary and totals too.
3. The node returns the entire assistant message. The browser receives the validated controls. Filtering a row changes your view locally without another model request.

## Use your own model

If your project already exports a tool-capable chat model as `llm`, replace the demo model import and initialization in `graph_ui.py` with these lines.

```python
from models import llm

model = arvadio.ui(llm)
```

The model now needs a source for the numbers. For a practice run, send “Chart monthly revenue for Oct 36600, Nov 38300, Dec 42800.” For company data, have an authorized [lookup tool](https://arvadio.github.io/langchain/tools/) select the rows before the display node. Compute financial totals in Python and compare the output with those totals. A model can miscopy a figure.

If you see text instead of a chart, open Activity and check [UI01](https://arvadio.github.io/errors/#ui01). For the underlying message format see [interactive tools](https://arvadio.github.io/first-graph/#interactive-tools).

---

# What is Arvadio?

Source: https://arvadio.github.io/overview/

Choose a starting point for an existing Python agent, a new LangGraph workflow or an offline chat. Trace the first request from browser to Python.

Arvadio is an AI Agent Development Toolkit. Run an existing Python workflow in a browser, follow its tool calls and inspect how it responds before sharing it.

## Choose your starting point


- [I have an agent](https://arvadio.github.io/quickstart/existing/): Import a callable or compiled graph without rebuilding it.
- [I want a local demo](https://arvadio.github.io/quickstart/): Run a working order lookup with no account or API key.
- [I use LangGraph](https://arvadio.github.io/quickstart/langgraph/): Watch a graph retain state across turns.
- [I use ChatOpenAI](https://arvadio.github.io/quickstart/openai/): Stream a model response with your own credentials.


## Follow one request

Install with `pip install arvadio` or `uv add arvadio`. Save this as `app.py`.

**app.py**

```python
import arvadio

def route(question):
    return "Billing team" if "invoice" in question.lower() else "Support team"

arvadio.serve(route, suggestions=["Where is my invoice?"])
```

```bash
arvadio run app.py --no-share
```

1. Select **Where is my invoice?** in the browser. The client submits the message for the active thread.
2. The Python server invokes your function. Here a string check chooses the answer. No model runs.
3. The client displays **Billing team**. Ask **Can I change my address?** to take the other branch.
4. Replace the function with your own workflow. Your application still owns retrieval, model selection, prompts and business actions.

## What to inspect next

| Question | Where to look |
|---|---|
| Why did the answer arrive all at once? | [Streaming and buffering](https://arvadio.github.io/streaming/) |
| Where are my previous messages? | [Threads](https://arvadio.github.io/threads/) and [storage](https://arvadio.github.io/persistence/) |
| Can the user approve a write? | [Human-in-the-loop](https://arvadio.github.io/workflows/) |
| Why did a chart become text? | [Display diagnostics](https://arvadio.github.io/generative-ui/debugging/) |
| Can I open it on a phone? | [Sharing and privacy](https://arvadio.github.io/sharing/) |

Check [your installed version](https://arvadio.github.io/versions/) before using examples added in 0.11.1. Keep the local server private while testing with customer data.

---

# Persistence and storage

Source: https://arvadio.github.io/persistence/

Decide where to store UI history, graph checkpoints and facts shared across conversations.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](https://arvadio.github.io/installation/). This example runs locally without a provider account.

**app.py**

```python
import arvadio

def lookup(order):
    status = {"A104": "Packed", "B225": "In transit"}
    return status.get(order.strip().upper(), "Order not found.")

arvadio.serve(lookup, history="browser", storage="orders-ui.sqlite3")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send **A104**, stop the server and start it again in the same folder. Use the original browser profile and address. Reopen the order and check the saved answer.

## How it works

Arvadio storage tracks conversation metadata and execution state. A plain function receives the current input. Saving the transcript does not give that function memory. A compiled graph uses its own checkpointer for resumable state. A LangGraph store is a separate location for longer-lived application data.

Use `storage=":memory:"` for disposable UI storage. For old checkpoints, use [personal history](https://arvadio.github.io/chat-history/) with your existing connection. `thread_ids` supplies IDs and `history_mapper` maps nonstandard graph state into visible turns.

## If it fails

A new empty file often means a changed working directory. Resolve the path before reopening. Do not delete a database to fix a missing sidebar. Check independent retention policies for UI records, source documents and graph checkpoints.

## Next steps

[Saver choices](https://arvadio.github.io/memory/savers/) · [Async databases](https://arvadio.github.io/memory/async/) · [Private sharing](https://arvadio.github.io/sharing/)

---

# Build your first chat app

Source: https://arvadio.github.io/quickstart/

Run a local order lookup in one Python file, test it in the browser and connect an existing LangChain or LangGraph workflow.

Build a chat that answers “Where is my order?” from two sample records. You'll see exactly what passes from the chat box to your function and back. No model account, API key or Node installation is needed.

## 1. Install Arvadio

Use Python 3.11–3.14 in a new folder. If you already [installed Arvadio](https://arvadio.github.io/installation/), skip to step 2.

With a Python environment active, run `pip install arvadio`. With uv, run `uv init --bare` in an empty folder and then `uv add arvadio`. Skip initialization inside an existing uv project.

## 2. Save one file

The function receives a string when you send a message. It removes extra spaces and normalizes the ID so `a104` and `A104` find the same record. The returned text becomes the assistant's reply.

**app.py**

```python
import arvadio

orders = {"A104": "Packed", "B225": "In transit"}

def track(message: str) -> str:
    order_id = message.strip().upper()
    return orders.get(order_id, "Check the order ID on your receipt.")

arvadio.serve(track, title="Order lookup", suggestions=["A104", "B225"])
```

## 3. Start the chat

In the folder containing `app.py`, run one command using the environment you chose above.

**pip environment**

```bash
arvadio run app.py --no-share
```

**uv project**

```bash
uv run arvadio run app.py --no-share
```

Open the local URL printed by the CLI. The default is [http://127.0.0.1:8501](http://127.0.0.1:8501).

| Send | Expected reply |
| --- | --- |
| `A104` | Packed |
| `b225` | In transit |
| `Z999` | Check the order ID on your receipt. |

Press Ctrl+C to stop. Add `"C310": "Delivered"` to the dictionary, restart and ask about `C310`. This small change lets you check that you're running the file you just edited.

## 4. Connect your own code

Already have a chain or graph called `app` in `main.py`? Replace the contents of `app.py` with the following and run the same command.

```python
import arvadio
from main import app

arvadio.serve(app, title="Support desk")
```

A plain function sees the latest message. For free-form questions like “Where is B225?”, try [the LangGraph shipment example](https://arvadio.github.io/examples/). For follow-up questions that refer to earlier messages, add a [checkpointer](https://arvadio.github.io/memory/savers/). Before using real customer data, check that the signed-in customer can access each requested order.

[Build a LangChain workflow](https://arvadio.github.io/first-chain/) · [Build a graph](https://arvadio.github.io/first-graph/) · [Troubleshoot startup](https://arvadio.github.io/troubleshooting/)

---

# Connect an existing agent

Source: https://arvadio.github.io/quickstart/existing/

Keep your agent code in its current module and launch Arvadio from a separate entry point.

## Try it locally

Install Arvadio in the same environment as your project. Export your existing callable, runnable or compiled graph as `app`. For a working offline example, copy the [counting graph](https://arvadio.github.io/quickstart/langgraph/) into `main.py` without its last serve call. Keep this file beside `main.py`.

For a minimal two-file check, use this temporary agent in a fresh directory. Skip this file when your project already exports `app`.

**main.py**

```python
def app(question):
    return "Billing" if "invoice" in question.lower() else "Support"
```

Save this launcher next to your agent.

**app.py**

```python
from main import app
import arvadio

arvadio.serve(agent=app, stream=True, threads=True)
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send a question your terminal agent already handles. Compare one turn with a fresh terminal session. Reopen the same chat for a follow-up.

## How it works

Importing main executes its top-level statements. Keep graph construction there and move terminal input loops under `if __name__ == "__main__":`. Arvadio accepts the existing compiled object. It does not need another model to show a text answer. Graph memory still depends on the graph’s own checkpointer.

## If it fails

If startup waits at a terminal prompt, check for an unguarded input loop. If the agent expects a dictionary other than messages, map the input explicitly with [input_mapper](https://arvadio.github.io/api-internals/).

## Next steps

[Existing database](https://arvadio.github.io/chat-history/) · [Compare responses](https://arvadio.github.io/debugging/streaming-history/)

---

# Quickstart with LangGraph

Source: https://arvadio.github.io/quickstart/langgraph/

Watch a compiled graph remember earlier turns without sending messages to a provider.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](https://arvadio.github.io/installation/). This example runs locally without a provider account.

**app.py**

```python
import arvadio
from langchain_core.messages import AIMessage
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.checkpoint.memory import InMemorySaver

def count(state):
    turns = sum(m.type == "human" for m in state["messages"])
    return {"messages": [AIMessage(content=f"Question {turns}")]}

builder = StateGraph(MessagesState)
builder.add_node("count", count)
builder.add_edge(START, "count")
app = builder.compile(checkpointer=InMemorySaver())
arvadio.serve(app, threads=True, history="browser")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send **Hello** twice. Expect **Question 1**, then **Question 2**. Open a new chat and send it again. Expect **Question 1**.

## How it works

Arvadio calls the compiled graph with a human message and a thread ID. LangGraph retrieves the checkpoint for that ID. The MessagesState reducer appends each new message. Returning only the new assistant message keeps the update small. The node produces a complete message in one step.

## If it fails

If the count keeps restarting, check that you reuse one compiled graph and one saver. Restarting Python clears InMemorySaver. For an existing SQLite graph, keep its original saver.

## Next steps

[Connect SQLite](https://arvadio.github.io/chat-history/) · [Stream one node](https://arvadio.github.io/streaming/) · [Use a model in the graph](https://arvadio.github.io/first-graph/)

---

# Quickstart with ChatOpenAI

Source: https://arvadio.github.io/quickstart/openai/

Connect a chat model directly and check a streamed answer before adding a graph.

## Try it locally

This example can incur provider charges. For a free local walkthrough use the [offline quickstart](https://arvadio.github.io/quickstart/). Install `pip install arvadio langchain langchain-openai` or `uv add arvadio langchain langchain-openai`. Set `OPENAI_API_KEY` through your secret manager and `OPENAI_MODEL` to a chat model available to your account.

**app.py**

```python
import os
import arvadio
from langchain.chat_models import init_chat_model

model = init_chat_model("openai:" + os.environ["OPENAI_MODEL"])
arvadio.serve(model, stream=True, title="Release notes")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Ask **Rewrite “Fixed a crash on empty uploads” in plain English.** Expect a short explanation. Exact words and chunk sizes depend on the model.

## How it works

The openai prefix selects ChatOpenAI. LangChain reads credentials from the server environment. The browser sends a message to Arvadio. The chat model receives the conversation and produces message chunks. Arvadio sends available text to the browser and saves the completed turn. This example registers no tools.

## If it fails

For a missing variable, set it in the same shell that starts the server. For a 401 check credentials, for a 403 check model access and for a 429 check quota and retry timing. Never paste a key into chat or an issue.

## Next steps

[Other providers](https://arvadio.github.io/providers/) · [Stream timing](https://arvadio.github.io/streaming/)

---

# Stop, regenerate and continue

Source: https://arvadio.github.io/run-controls/

Cancel an unfinished reply and decide when repeating a turn is safe.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](https://arvadio.github.io/installation/). This example runs locally without a provider account.

**app.py**

```python
import time
import arvadio

def report(question):
    for day in ("Monday", "Tuesday", "Wednesday"):
        yield f"{day} checked.\n\n"
        time.sleep(1)  # Simulate waiting for each independent read.

arvadio.serve(report, stream=True, allow_regenerate=True)
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send **Check this week**. Stop after Monday. Start another turn and let all three days finish. On an eligible completed reply try Regenerate.

## How it works

Stop requests cancellation. Blocking work can finish before Python observes the request. It cannot undo a completed API operation. Regeneration is disabled by default. A checkpointer and standard message state are required to replay eligible graph turns. Continue is available for eligible output-limit interruptions and asks for additional generation.

## If it fails

If a button is absent check the turn state and replay eligibility. Never use regeneration to repeat a transfer. Deduplicate writes in the application and check external state before retrying.

## Next steps

[Checkpoint recovery](https://arvadio.github.io/langgraph/recovery/) · [Interrupted streams](https://arvadio.github.io/debugging/streaming-history/)

---

# From a message to a streamed reply

Source: https://arvadio.github.io/runtime/

Trace a Python or LangGraph turn from the React composer through FastAPI, worker execution, SSE replay, checkpoint reads and the final chat snapshot.

A chat has three different identifiers. The **thread ID** chooses a conversation. An **execution ID** identifies one attempt to answer. The **event sequence** is a position inside that attempt. Reconnecting to a stream uses the last two values. Submitting a new question starts another execution.

## Observe a turn without a model

Install Arvadio, save this file and run `arvadio run app.py --no-share`. This generator yields three pieces slowly enough to see them arrive separately.

**app.py**

```python
from time import sleep
import arvadio

def status(question: str):
    yield "Searching the incident log… "
    sleep(0.2)
    yield "Search recovered at 09:40 UTC. "
    sleep(0.2)
    yield f"Your question was **{question}**."

arvadio.serve(status, storage="incident.sqlite", title="Status desk")
```

Send **Is search back?**. Use your browser’s Network panel to filter for `api/`. Ignore unrelated refreshes. Find the request that submits the question, then follow that execution ID through the response stream. Avoid sharing unedited network captures because they may contain conversation data.

## 1. Startup and the first conversation

[serve and create_app](https://github.com/arvadio/arvadio/blob/main/src/arvadio/__init__.py) validate options before opening a port. The launcher prepares the app and starts Uvicorn. A function becomes a LangChain RunnableLambda. A compiled graph keeps its own saver. The React client is built into the wheel. It requests configuration, lists chats and creates a thread when needed.

[server.py](https://github.com/arvadio/arvadio/blob/main/src/arvadio/server.py) resolves an owner for each API request. A development browser receives a random HTTP-only cookie. The database uses its SHA-256 digest as the owner. A personal catalog uses the local owner. A production identity derives ownership from tenant and subject. Opening another browser profile can therefore show an empty list even if the same database is open.

`POST /api/chats` calls `Store.create(owner)`. It generates a random UUID using `uuid4().hex` and inserts a row with status `new`, an empty execution ID, empty history and the title **New Chat**. The list endpoint filters unused rows. A new chat does not call your model. The first accepted question supplies the graph's `configurable.thread_id` and metadata.

## 2. Admission and execution

`POST /api/run` includes the thread ID, the execution value last seen by the browser and one kind of input. The server checks ownership and validates the request. With a request key it compares a digest of the request with the stored digest. An identical retry returns the existing execution. Reusing that key for different content gives HTTP 409. Never treat a retry as evidence that an external side effect failed.

[Manager.submit](https://github.com/arvadio/arvadio/blob/main/src/arvadio/engine.py) checks the current run, capacity, pending checkpoints and input size. It creates a new execution UUID, records the run and starts a worker or queues a PostgreSQL job. The HTTP response can return before any model token exists.

| Input | What reaches Python |
| --- | --- |
| Ordinary function | Current prompt as a string, unless a mapper transforms it |
| Compiled graph | A new HumanMessage under messages, plus the thread configuration |
| Pending approval | A Command with resume values keyed by interrupt ID |
| Pending work | A continuation with no new user message |
| Regeneration | An eligible earlier checkpoint selected for replay |
| File upload | The question and a tuple of UploadedFile objects go to file_mapper |

## 3. How text leaves the model

[adapters.py](https://github.com/arvadio/arvadio/blob/main/src/arvadio/adapters.py) selects the execution method. A synchronous RunnableLambda uses `stream`. Other runnable streams use `astream` bridged to the consumer. An output mapper needs a complete object, so it waits for invoke or ainvoke. A single returned string cannot be split into genuine provider tokens after the model finishes.

Graph execution requests LangGraph v2 events with subgraphs enabled. An explicit `async_loop` owns asynchronous resources. Graphs with no saver or an in-memory saver use the asynchronous path by default. A synchronous durable saver uses the graph's synchronous stream.

| LangGraph event | Arvadio behavior |
| --- | --- |
| messages | Append visible assistant content. Ignore UI tool chunks, excluded node names and messages tagged nostream. In Arvadio 0.11.1, append the native text in order without inserting separators between IDs. |
| values | Keep the latest root state. At completion use the saved snapshot when one exists. |
| custom | A dictionary with type status and a string message becomes a progress item in Activity. |

**Earlier behavior in 0.11.0.** The worker batches draft writes at about 50 ms intervals. Short answers can go straight to the completed snapshot. A fast final fragment can be absent from the durable event log even when the saved reply is complete.

**Arvadio 0.11.1.** The worker sends text to connected local subscribers immediately. A separate writer stores cumulative snapshots and flushes the tail before the terminal status. The [native delivery guide](https://arvadio.github.io/streaming/#native-delivery-on-the-development-branch) explains the differences between the local feed, a remote replica and Quick Tunnel polling.

## 4. How SSE reaches React

For an active same-process execution, the 0.11.1 client subscribes after admission. A live ID such as `live-5` identifies an event on that execution, not a position in the database. A reconnect can use a different server. Always pass the original Last-Event-ID unchanged, handle replacement text and fetch the final snapshot after `done`.

The SQLite [store](https://github.com/arvadio/arvadio/blob/main/src/arvadio/store.py) compares the new partial with the previous one. When the old string is a prefix it emits the suffix as a delta. A rewrite emits replacement text. The following is a simplified wire example.

```text
id: 5
data: {"delta":"Search "}

id: 6
data: {"delta":"recovered."}

data: {"done":true}
```

The client subscribes to `GET /api/events?id=…&execution=…`. FastAPI returns a streaming response. The SQLite store reads up to 16 frames per batch and retains up to 128 recent frames per execution. The server uses the Last-Event-ID cursor on reconnect. A gap or cursor ahead of the stored sequence triggers a replacement snapshot with resync. Legacy JSON storage uses a different polling path without the SQLite frame ledger.

[subscribe in api.ts](https://github.com/arvadio/arvadio/blob/main/web/src/api.ts) updates text and Activity separately. It can retry an interrupted SSE connection four times at 1.2 second intervals. It ignores individual UI frames and loads the authorized final chat snapshot at completion. Thus a recorded ui.create frame and a visible widget are separate checkpoints in diagnosis. Quick Tunnels use the client polling path described in [sharing](https://arvadio.github.io/cli/#cloudflare).

## 5. Completion and cancellation

For a plain function Arvadio appends the question and assembled answer to chat history. For a checkpointed graph it derives messages from state. A title model may supply a short title on the first successful turn. Without one, the first message supplies up to 60 characters. Manually edited titles take precedence.

Closing a tab only disconnects the reader. Stop asks the server to drain the active execution. A blocking call may return before cancellation takes effect. Inspect external actions before retrying. If a provider signals a length limit, check the output budget separately from transport errors.

## Three experiments

1. Change `stream=False` in the serve call. You still get the full final answer. The provider may still stream internally.
2. Increase both sleeps to three seconds and refresh after the first phrase. Compare the execution ID before and after reconnection.
3. Restart with the same SQLite path and browser profile. Compare the sidebar with a second profile. Then ask a follow-up. A visible transcript alone does not add past turns to a plain function's arguments.

Continue with [saved conversation discovery](https://arvadio.github.io/chat-history/), [filtering graph nodes](https://arvadio.github.io/streaming/) and the [HTTP contract](https://arvadio.github.io/protocol/).

---

# Sharing and privacy

Source: https://arvadio.github.io/sharing/

Move a local demo onto a private network without exposing the developer’s checkpoint history.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](https://arvadio.github.io/installation/). This example runs locally without a provider account.

**app.py**

```python
import arvadio

def lookup(order):
    status = {"A104": "Packed", "B225": "In transit"}
    return status.get(order.strip().upper(), "Order not found.")

arvadio.serve(lookup, history="browser", host="127.0.0.1")
```

```bash
arvadio run app.py --no-share
```

## Check the result

First verify **A104** locally. For a private LAN demo remove the explicit host and use `arvadio run app.py --host 0.0.0.0 --no-share`. Open the printed network address on another device, keeping any access fragment intact.

## How it works

Binding all interfaces makes the server reachable wherever routing and firewall rules permit. With browser history, separate clients receive separate conversation scopes. This does not enforce permissions on your application data. For a persistent graph keep its compiled saver and remove the personal `db=conn` history index. Existing personal threads stay private.

## If it fails

If startup reports personal database history, check for `history="local"` or `db`. For a temporary public tunnel use the [Cloudflare guide](https://arvadio.github.io/cli/#cloudflare). Anyone holding a live share link can use exposed tools. Test with synthetic data.

## Next steps

[Storage ownership](https://arvadio.github.io/persistence/) · [Authenticated deployment](https://arvadio.github.io/production/)

---

# Streaming

Source: https://arvadio.github.io/streaming/

Stream only the final LangGraph response in Arvadio and keep intermediate workflow messages out of chat.

`stream=True` publishes eligible assistant text progressively. Use `stream=False` to wait for a completed answer. Neither option changes what an upstream model can produce.

## Start without a provider

Save this as `progress.py`. Run `arvadio run progress.py --no-share` and send **orders**.

```python
import time
import arvadio

def check(service):
    yield f"Checking {service}…\n\n"
    time.sleep(1)  # Stand-in for an external status request.
    yield "All systems operational."

arvadio.serve(check, stream=True)
```

Expect **Checking orders…** before the final status. Set `stream=False`, restart and compare. In a real project replace the pause with the lookup. Do not split a completed response into characters.

| Parameter | Default | Behavior |
|---|---|---|
| `stream: bool` | `True` | Controls progressive publication to the client. |
| `stream_nodes: list[str] or None` | `None` | For a graph, restrict live text to named nodes, for example `["write"]`. It does not remove messages from checkpoints. |

A provider can emit tokens while a graph node calls `model.invoke()` if its LangChain integration supports the streaming callback path. [LangGraph message events](https://docs.langchain.com/oss/python/langgraph/streaming) carry chunks and metadata. The graph selects its stream modes, the provider supplies available content and Arvadio controls what reaches the browser. A single complete result offers no intermediate text.

### Apply it to an incident workflow

Turn a technical incident timeline into a customer update. Show only tokens from the final writing node while retaining earlier updates in the current thread.

[Configure your provider](https://arvadio.github.io/providers/) first. Set `CHAT_MODEL` in the environment where you launch the server.

## 1. Build with LangGraph

Save this as `main.py`.

**main.py**

```python
from os import environ
from langchain.chat_models import init_chat_model

model = init_chat_model(environ["CHAT_MODEL"])

from langgraph.graph import START, MessagesState, StateGraph
from langgraph.checkpoint.memory import InMemorySaver
from langchain_core.messages import SystemMessage

def write(state):
    instruction = SystemMessage(content="Summarize known impact and next steps. Do not invent an ETA.")
    return {"messages": [model.invoke([instruction, *state["messages"]])]}

builder = StateGraph(MessagesState)
builder.add_node("write", write)
builder.add_edge(START, "write")
app = builder.compile(checkpointer=InMemorySaver())
```



## 2. Stream the customer update

Set `stream_nodes` to the name of the node that writes the public reply. If your graph calls it `compose`, replace `write` below. Save `app.py` beside `main.py`.

**app.py**

```python
import arvadio
from main import app

arvadio.serve(app, title="Incident updates", stream=True, stream_nodes=["write"])
```

## 3. Check the result

**pip environment**

```bash
arvadio run app.py --no-share
```

**uv environment**

```bash
uv run arvadio run app.py --no-share
```

Send `09:10 checkout errors increased. 09:18 rollback started.` Reload the tab during a long response. The client reconnects to the active run and reads the saved transcript at completion.

## Before deployment

Use a provider with token streaming. For a provider that only sends a final message, the UI displays a waiting indicator. Disable buffering for `/api/events` on reverse proxies. Stop requests are cooperative and a blocking tool may finish first. A model output limit is different from a dropped connection. See [diagnostics](https://arvadio.github.io/errors/).

[Browse project examples](https://arvadio.github.io/examples/) · [Find an error](https://arvadio.github.io/errors/) · [Python reference](https://arvadio.github.io/reference/)

## Three examples to try

1. Ask for a one-line answer to measure the delay before the first text.
2. Ask for a numbered list of ten items. Check the last number after the stream finishes.
3. Stop a long answer and send a new message. Check whether the underlying provider also stops generating.

## Debug the boundary that stopped moving

Use the [offline three-chunk generator](https://arvadio.github.io/runtime/) to isolate transport from the provider. If its phrases arrive separately, compare the provider stream with the graph's messages events. If the graph produces deltas but the interface only shows the final reply, check stream_nodes, nostream tags, output mapping and proxy buffering in that order. A callable returning one string has no earlier chunk to publish.

A saved graph can show an answer that differs from its live draft. Live text uses eligible assistant chunks. The final transcript uses the saved snapshot and the history mapper. Filtering a node out of live streaming alone does not remove it from state. To hide intermediate model reasoning from chat, store approved display messages separately and expose those through a history mapper.

<span id="native-delivery-on-the-development-branch"></span>

## Native delivery

A compiled graph runs once. Arvadio requests LangGraph v2 message, state and custom events together. The SQLite path iterates `graph.stream()`. The async path uses `graph.astream()` on the configured event loop or a worker loop where supported. In a streaming LangGraph run, a node can call `llm.invoke(state["messages"])` and still produce message chunks if the model supports streaming and callback propagation. A provider returning one completed message gives the UI one update.

Each public text fragment comes from the framework. Arvadio checks `stream_nodes` and the `nostream` tag, keeps display tool arguments out of the text and reports tool activity separately. Reasoning blocks stay out of public reply text. A custom progress event can update Activity while an external tool is running. If your graph uses several agents, select the public writer and map the final history to the same public outputs.

### From model to browser

1. The run endpoint admits the request and returns an execution ID. The client opens `/api/events` with the chat and execution IDs.
2. For a connected client on the same server, the worker publishes each available text delta to a local feed before submitting a storage snapshot. The feed is scoped to the authenticated owner, chat and execution. The browser can paint plain text while Markdown formatting loads. Several deltas may arrive within one browser paint.
3. The writer keeps at most one outstanding snapshot and one latest cumulative draft per execution. It flushes pending text before committing the terminal status, including on cancellation and exceptions. The graph's own checkpointer and callbacks can still add latency.
4. Treat SSE IDs as opaque. Reconnect using Last-Event-ID. Apply `delta` by appending and `replace` by replacing the draft. A slow consumer can receive a complete replacement after falling behind the 256-event live window. When the run finishes, load the authoritative transcript. Never rerun the agent to recover a broken stream.
5. A different replica reads the durable log. It can deliver grouped updates and has a separate replay cursor. Cloudflare Quick Tunnel clients poll for snapshots because that service does not support SSE. Use a direct connection or an SSE-capable reverse proxy to measure native delivery. The supplied Nginx configuration disables response buffering.

### Plain Python and other SDKs

```python
import arvadio

def progress(question):
    yield "Checking available records…\n\n"
    yield lookup_records(question)  # your existing function returning text

arvadio.serve(progress, stream=True)
```

A generator can send a first update before a slow lookup. A function returning one string, a structured `output_mapper` or a non-streaming SDK call finishes before text is available. Arvadio does not animate a finished string into fake tokens.

The [SDK adapter guide](https://arvadio.github.io/compatibility/) distinguishes final-output adapters from native text streams. Verify that all emitted text can be shown to the user before enabling streaming for a tool-using agent.

## Locate a slow first response

In Arvadio 0.11.1, run locally with `arvadio run app.py --no-share --debug`. Open the Inspector for a finished streaming turn and find **STREAM**. The server measures elapsed time from execution start to the first and last nonempty visible text updates, the longest gap between them, and character and chunk counts. A chunk can contain many tokens. No visible text is possible for a tool-only turn. A single chunk has no inter-chunk gap.

Compare the server timings with the first text event in the browser network panel and a browser performance recording. If the first server update is late, check retrieval and model startup. If updates arrive together in the browser, compare a direct connection with your proxy and check buffering. If the browser receives events early but paints late, inspect main-thread work. Server timing alone cannot measure provider generation or browser paint.

The stream trace stores counts and timing without copies of the prompt or reply. A burst can share one browser connection wake-up. The server retains up to 256 recent live frames per execution and sends a cumulative replacement to a reader that falls behind that window.

---

# Build a support desk with approvals

Source: https://arvadio.github.io/support-desk/

Follow a test refund through LangGraph state, checkpoint recovery, role checks and an idempotent ledger.

**20 minutes · Python 3.12 · no paid API**. First learn the interrupt locally. Then use the mounted reference to test login, reboot and repeated decisions.

## Save a decision across restarts

Install `python -m pip install "arvadio[sqlite]==0.11.1"` or `uv add "arvadio[sqlite]==0.11.1"`. Save both files in an empty folder.

**main.py**

```python
import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.types import interrupt

conn = sqlite3.connect("support.sqlite", check_same_thread=False)

def review(state):
    request = state["messages"][-1].content
    answer = interrupt({"question": f"Approve {request}?",
                        "choices": ["Approve", "Reject"]})
    return {"messages": [("assistant", "Approved" if answer == "Approve" else "Declined")]}

graph = (StateGraph(MessagesState).add_node("review", review)
         .add_edge(START, "review").compile(checkpointer=SqliteSaver(conn)))
```

**app.py**

```python
from main import graph
import arvadio

arvadio.serve(graph, share=False, storage="sidebar.sqlite", title="Order review")
```

Run `arvadio run app.py --no-share` or `uv run arvadio run app.py --no-share`. Type `Return A104`, stop with Ctrl+C at the decision, restart on the same port and reopen the chat in the same browser. Choose **Reject**. Expect **Declined**. Send another request to continue the same thread.

```text
Human message → review node → checkpoint holds pending question
Restart → load same thread → decision → review reruns → assistant reply
```

![A pending shipping refund in the local Order review app](https://arvadio.github.io/review-chat.png)

LangGraph re-enters the node when you resume. Put irreversible operations after the interrupt and use a business key. This local demo has no identity check and performs no refund.

## Exercise the mounted project

[Download the standalone support desk](https://arvadio.github.io/support-desk.zip) and extract it into an empty directory. Open the folder containing `compose.yaml`. These tests run against the installed package with a simulated identity. You can skip Docker and the login provider for this step.

```bash
uv venv
uv pip install "arvadio[sqlite,oidc]==0.11.1" pytest httpx
uv run --no-sync python -m pytest tests/test_company.py tests/test_operations.py
```

With pip, activate a virtual environment, run `python -m pip install "arvadio[sqlite,oidc]==0.11.1" pytest httpx` then `python -m pytest tests/test_company.py tests/test_operations.py`. See the included README for the Docker setup and gateway configuration.

The test identity owns A104. The workflow reads only that tenant and customer, pauses for a manager, then writes a simulated refund once. The same owner needs both roles. Independent supervisor delegation requires a separate domain approval service. No payment API is called. The database record is the source of truth for this demonstration. Real payments require provider idempotency keys, an outbox and reconciliation.

![Harbor support asking for a decision on a simulated 1200-cent refund.](https://arvadio.github.io/support-review.png)

For deployment use [the HTTPS guide](https://arvadio.github.io/production/). If a restart loses a chat, compare the two database paths and identity before trying again. [Troubleshoot history](https://arvadio.github.io/troubleshooting/). Stop the app before removing your test folder.

## Three examples to try

1. Create a ticket with a distinctive subject and reopen it after refreshing.
2. Restart using the same database and check that the thread ID stays stable.
3. Run the supplied isolation test with two identities before moving beyond localhost.

---

# Threads and chat history

Source: https://arvadio.github.io/threads/

Separate the conversation picker from the memory used by your agent.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](https://arvadio.github.io/installation/). This example runs locally without a provider account.

**app.py**

```python
import arvadio
from langchain_core.messages import AIMessage
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.checkpoint.memory import InMemorySaver

def count(state):
    turns = sum(m.type == "human" for m in state["messages"])
    return {"messages": [AIMessage(content=f"Question {turns}")]}

builder = StateGraph(MessagesState)
builder.add_node("count", count)
builder.add_edge(START, "count")
app = builder.compile(checkpointer=InMemorySaver())
arvadio.serve(app, threads=True, history="browser")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send **First**, then **Second**. Start another chat, then reopen the first and send **Third**. Its counter should reach 3. Change `threads` to `False` and restart. The chat picker disappears.

## How it works

The default `threads=True` exposes the picker. A new thread gets its own identifier. Reopening a thread reuses its identity for subsequent graph turns. Hiding navigation does not delete messages, disable the checkpointer or anonymize stored data. Browser history scopes access by browser identity. It is separate from the graph’s state.

## If it fails

A different browser profile, origin or cleared site data can change the visible list. Check the original profile first. An in-memory saver also loses graph state when Python exits.

## Next steps

[Persistence and storage](https://arvadio.github.io/persistence/) · [Reopen old SQLite threads](https://arvadio.github.io/chat-history/)

---

# Tools and activity

Source: https://arvadio.github.io/tool-activity/

Follow a read-only tool call from a user question to its result without opening up sensitive arguments.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](https://arvadio.github.io/installation/). This example runs locally without a provider account.

**app.py**

```python
import arvadio
from langchain_core.tools import tool

@tool
def stock(sku: str) -> str:
    """Look up stock for an exact product code."""
    return {"T12": "12 available"}.get(sku, "Unknown SKU")

def check(sku, config):
    return stock.invoke({"sku": sku.strip()}, config=config)

from langchain_core.runnables import RunnableLambda
arvadio.serve(RunnableLambda(check), show_tool_details=False)
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send **T12** and open Activity. Look for the stock call and the answer **12 available**. Send **X99** to see a successful lookup with no matching record.

## How it works

RunnableLambda forwards the invocation configuration to the tool. The callback records its start and finish. A tool can complete normally even if it finds no match. Keep `show_tool_details=False` when inputs may contain private data. `agent_names` labels steps. Use `redact` to sanitize displayed details.

## If it fails

If there is an answer but no tool event, check whether the call used the framework tool interface and received the active callbacks. A direct Python dictionary lookup emits no tool event.

## Next steps

[Approval gates](https://arvadio.github.io/workflows/) · [Tool failures](https://arvadio.github.io/debugging/tools-graphs/)

---

# File uploads

Source: https://arvadio.github.io/uploads/

Accept a CSV attachment in Python without hardcoding a local path or sending the file to a model.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](https://arvadio.github.io/installation/). This example runs locally without a provider account.

**app.py**

```python
import csv
import io
import arvadio

def summarize(question, files):
    rows = []
    for upload in files:
        if not upload.name.lower().endswith(".csv"):
            return "Choose a CSV file."
        records = csv.DictReader(io.StringIO(upload.data.decode("utf-8-sig")))
        rows.append(f"{upload.name} contains {sum(1 for _ in records)} records.")
    return " ".join(rows)

def answer(value):
    return value

arvadio.serve(answer, file_mapper=summarize)
```

```bash
arvadio run app.py --no-share
```

## Check the result

Attach a UTF-8 file called `items.csv` containing these three lines and send **Count records**. Expect two records.

```csv
sku,units
T12,12
T13,3
```

## How it works

For a turn with attachments the mapper receives the question and a tuple of UploadedFile objects. Its return value becomes the agent input. For a plain text turn the function receives the normal input. Arvadio does not choose an embedding model or build a permanent index here.

## If it fails

Check the file encoding and header row. Treat filenames and contents as untrusted input. Do not use filenames as server paths. Store an authorized document identifier yourself for later retrieval.

## Next steps

[PDF retrieval and embeddings](https://arvadio.github.io/langchain/uploads/) · [Retrieval tools](https://arvadio.github.io/langchain/rag/)
