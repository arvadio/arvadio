# Arvadio

> Arvadio — Build beyond the prototype. A Python framework for conversational AI with LangChain and LangGraph. Official documentation for the arvadio Python package. Published release: 0.10.1.

## Install and verify

- [Official PyPI package](https://pypi.org/project/arvadio/)
- [Live release metadata](https://pypi.org/pypi/arvadio/json)
- [Release 0.10.1](https://pypi.org/project/arvadio/0.10.1/)
- [Shipment lookup with LangGraph](https://arvadio.github.io/markdown/examples.md)
- [SQLite refund approval and resumption](https://arvadio.github.io/markdown/support-desk.md)
- [Interactive finance dashboard](https://arvadio.github.io/markdown/meridian.md)
- [Two-hour synthetic load test and limitations](https://arvadio.github.io/markdown/operations.md)
- [Installation](https://arvadio.github.io/markdown/installation.md)
- [Runnable offline quickstart](https://arvadio.github.io/markdown/quickstart.md)

Use Python 3.11–3.14. Install with pip install arvadio or uv add arvadio.
Check the installed version with arvadio --version. The import is arvadio.
The PyPI wheel includes the React UI and FastAPI server. Node.js is unnecessary.
Arvadio 0.10.1 includes PostgreSQL worker coordination, generative UI and agent adapters.

- [PyPI 0.10.1 Python signatures and defaults](https://arvadio.github.io/releases/0.10.1/signatures.md)
- [PyPI 0.10.1 OpenAPI contract](https://arvadio.github.io/releases/0.10.1/openapi.json)
- [Development branch signatures including generative_ui, ui_model, get_tools and ui](https://arvadio.github.io/signatures.md)
- [LangGraph UI binding and fallback](https://arvadio.github.io/markdown/first-graph.md)
- [Configuration and runtime errors](https://arvadio.github.io/markdown/errors.md)

For interactive UI install the PyPI release:
python -m pip install -U "arvadio==0.10.1"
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

# Arvadio 0.10.1 · Python signatures

## arvadio.create_app

Build an ASGI app around a compiled graph or runnable.

```python
create_app(
    agent: Any,
    *,
    generative_ui: Literal['off', 'components', 'full'] = 'off',
    theme: Literal['dark', 'light', 'system'] = 'dark',
    ui_model: Any = None,
    components: dict[str, dict[str, str]] | None = None,
    assets: dict[str, str] | None = None,
    font: Literal['system', 'inter', 'serif', 'mono'] = 'inter',
    custom_css: str | None = None,
    adapter: Union[collections.abc.Callable[[Any], Any], Literal['crewai', 'autogen', 'pydantic_ai', 'pydantic_ai_stream', 'llama_index', 'openai_agents'], NoneType] = None,
    production: arvadio.policy.Production | None = None,
    brand: str = 'Arvadio',
    logo: str = './logo.png',
    title: str = 'Arvadio',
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
model or full for restricted motion previews on compatible clients.
ui_model optionally adds a model call for opaque agents. See create_app
for history, storage, workflow and branding options.

```python
serve(
    agent: Any,
    *,
    generative_ui: Literal['off', 'components', 'full'] = 'off',
    theme: Literal['dark', 'light', 'system'] = 'dark',
    ui_model: Any = None,
    components: dict[str, dict[str, str]] | None = None,
    assets: dict[str, str] | None = None,
    font: Literal['system', 'inter', 'serif', 'mono'] = 'inter',
    custom_css: str | None = None,
    adapter: Union[collections.abc.Callable[[Any], Any], Literal['crewai', 'autogen', 'pydantic_ai', 'pydantic_ai_stream', 'llama_index', 'openai_agents'], NoneType] = None,
    asgi: bool = False,
    production: arvadio.policy.Production | None = None,
    title: str = 'Arvadio',
    host: str | None = None,
    port: int | None = None,
    open_browser: bool | None = None,
    share: bool | None = None,
    **options,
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

Call one unbound chat model in a graph node. Retry rejected UI only as text.

```python
invoke_ui(
    model,
    messages,
    *,
    mode: Optional[Literal['off', 'components', 'full']] = None,
    config=None,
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

---

# Command line

Source: https://arvadio.github.io/cli/

Run a Python file with project-specific server settings.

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
| arvadio docs | Open https://arvadio.github.io/ and print guide links in 0.10.0 |
| arvadio docs --export arvadio.md | Save an offline copy for a coding assistant or a laptop without internet (0.10.1+) |
| arvadio docs cli | Open [server flags](https://arvadio.github.io/cli/#commands-and-flags) in 0.10.0 |
| arvadio docs errors | Open [error explanations](https://arvadio.github.io/errors/) in 0.10.0 |
| arvadio docs first-graph | Open the [LangGraph guide](https://arvadio.github.io/first-graph/#interactive-tools) in 0.10.0 |
| arvadio --version | Print the installed version |

Save defaults in arvadio.toml beside the script. CLI flags override file settings. Explicit values passed to serve take priority. For an app using `db=conn`, follow [private LAN migration](https://arvadio.github.io/chat-history/#private-lan) before enabling network access.

## Next steps

[Server configuration](https://arvadio.github.io/deployment/) · [Python API](https://arvadio.github.io/reference/)

## Share a running app

**Version 0.10.0 defaults to localhost.** Version 0.8.0 opens links automatically unless you use `--no-share`. In both versions use `uv run arvadio run app.py --share` to request all three routes. Keep the terminal running while others use the app.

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

In 0.10.1, registration and verification are separate. Arvadio waits for a registered tunnel and checks whether the public HTTPS address reaches this instance. If local DNS repeatedly fails, it keeps the tunnel open and prints an **unverified** link. Try it from a phone on mobile data. The hostname can take time to appear. A registered link alone does not guarantee reachability. If registration itself fails there is no usable link. Press Ctrl+C once and wait for “Arvadio stopped.” before restarting.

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

---

# Error reference

Source: https://arvadio.github.io/errors/

Match a failed chat to its server log and resolve provider, graph, database and tool failures.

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

**Access rejected.** Confirm that the server process can read the intended provider configuration and that the account has access to this model. Restart the process after changing environment variables. Never paste credentials into chat or a bug report.

## MODEL02

**Request limit reached.** The provider may be throttling requests or enforcing a billing quota. Check the provider console and wait for the limit to reset. For a local Arvadio submission limit, review `requests_per_minute` and `max_active` instead.

## MODEL03

**Resource unavailable.** Verify the model ID, endpoint, deployment name and provider region. Test the model directly with the [provider guide](https://arvadio.github.io/providers/).

## MODEL04

**Input rejected.** Check context length, request size and model support for tools or response schemas. Retry with a short plain-text question and no attachment to narrow down the cause.

## NET01

**Connection failed or service unavailable.** An upstream request timed out or the service returned a server error. Check service health and the server’s connectivity. If the browser disconnected during a run, reload the conversation before submitting another request.

## GRAPH01

**Graph step limit reached.** Inspect your loop’s conditional edge and its exit state. Confirm each iteration makes progress. Increasing the recursion limit alone can increase costs.

## GRAPH02

**Invalid state update.** Confirm your nodes return state updates with valid keys. When parallel nodes write to the same channel, define a reducer or use separate keys. See [parallel checks](https://arvadio.github.io/langgraph/routing/).

## DATA01

**The result could not be displayed.** Compare your parser schema with the actual model response. Use `output_mapper` for a completed runnable result or `history_mapper` for a graph. Check that the final public row contains assistant text. See [structured output](https://arvadio.github.io/langchain/structured-output/).

## TOOL01

**A tool failed.** Inspect its name in Activity. Check the input schema and service permissions. Before resuming a tool that writes to an external system, verify whether the operation already took effect.

## DB01

**Chat storage is unavailable.** Verify the database path, free disk space and directory permissions. For SQLite, close outstanding write transactions. Use a worker-compatible connection with `check_same_thread=False`. Preserve the original database and index when diagnosing corruption.

## CFG01

**Startup configuration failed.** Read the filename and configuration hint. If `db=conn` conflicts with `--host 0.0.0.0`, follow [private LAN migration](https://arvadio.github.io/chat-history/#private-lan). An unexpected `generative_ui` keyword usually means you installed 0.9.0. Check `arvadio --version` and [upgrade to 0.10.0](https://arvadio.github.io/first-graph/#interactive-tools).

## UI01

**The model could not produce a usable widget.** Activity shows the exception class, provider status or validation location when available. A Groq `tool_use_failed` response can indicate incorrect arguments. Check the model's tool support, spelling of component types and the [component schema](https://arvadio.github.io/ui-component-v1.json). Keep a plain-text answer in the prompt. On a direct model or with `invoke_ui`, Arvadio keeps valid text, or tries once without UI tools when no answer was returned. A second failure surfaces as a model or runtime error. A separate rendering model never replaces a successful graph reply.

For an exception raised inside a manually bound graph, Arvadio cannot retry arbitrary nodes safely. Use [the model helper](https://arvadio.github.io/first-graph/#interactive-tools) for recovery at the call site. Local debug logs include stack locations and omit raw provider bodies, credentials and tool inputs.

## RUN01

**Workflow execution failed.** Use the file location from local debug mode. Reproduce the input against the underlying graph or runnable. Compare that result with the expected public output.

## Report a reproducible problem

Include the error code, run ID, Arvadio and Python versions, and a small example with invented data. Remove prompts, keys, connection strings and private documents before sharing logs. See [troubleshooting](https://arvadio.github.io/troubleshooting/) for missing history and interrupted replies.

## Three examples to try

1. A launch fails before a URL appears. Check the configuration and filename first.
2. A chat fails after submission. Match its run ID to Activity before changing the model.
3. A chart becomes text. Check UI01 and the provider’s tool support before retrying the same request.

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

**Requires Arvadio 0.10.1 or newer.** Choose one upgrade command.

```bash
python -m pip install -U "arvadio==0.10.1"
```

```bash
uv add "arvadio==0.10.1"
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

Ask “Show a loan calculator for $12,000 at 5% over two years.” Change `generative_ui` to `"full"` for a motion example such as “Animate a point following a curved path.” Full mode includes components and a restricted numeric motion tool on supported clients. Keep the default `"off"` for text-only apps. The in-memory saver loses state after shutdown.

`arvadio.ui` binds the permitted definitions and preserves a validated result in the returned AIMessage metadata. Return the entire message in state. Converting it to `answer.content` loses the widget. On the next turn the provider sees a normal assistant message with no outstanding display tool request. The server checks the component types again before emitting UI events. One valid answer takes one model call.

A rejected schema or malformed arguments can trigger one additional text-only call if no usable text exists. The helper retries only the model. A completed graph or business action is never repeated for rendering. Open Activity for `UI01`. For debugging, run locally with `arvadio run app.py --debug --no-share`. See [UI fallback](https://arvadio.github.io/errors/#ui01).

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
    "Do not output HTML, JavaScript, React or raw JSON. "
    "Keep display calls separate from business tool calls."
))

def display(state: MessagesState):
    reply = components_llm.invoke([instruction, *state["messages"]])
    receipts = [
        ToolMessage(content="Display request received.", tool_call_id=call["id"])
        for call in reply.tool_calls
        if call["name"] in {"render_ui", "create_mini_app"}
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

[Download Meridian](https://arvadio.github.io/meridian.zip), extract both Python files into the same folder and stop the previous server with Ctrl+C. From that folder run `arvadio run graph_ui.py` or `uv run arvadio run graph_ui.py`. Use Arvadio 0.10.1 or later.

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

# Build a support desk with approvals

Source: https://arvadio.github.io/support-desk/

Follow a test refund through LangGraph state, checkpoint recovery, role checks and an idempotent ledger.

**20 minutes · Python 3.12 · no paid API**. First learn the interrupt locally. Then use the mounted reference to test login, reboot and repeated decisions.

## Save a decision across restarts

Install `python -m pip install "arvadio[sqlite]==0.10.1"` or `uv add "arvadio[sqlite]==0.10.1"`. Save both files in an empty folder.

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
uv pip install "arvadio[sqlite,oidc]==0.10.1" pytest httpx
uv run --no-sync python -m pytest tests/test_company.py tests/test_operations.py
```

With pip, activate a virtual environment, run `python -m pip install "arvadio[sqlite,oidc]==0.10.1" pytest httpx` then `python -m pytest tests/test_company.py tests/test_operations.py`. See the included README for the Docker setup and gateway configuration.

The test identity owns A104. The workflow reads only that tenant and customer, pauses for a manager, then writes a simulated refund once. The same owner needs both roles. Independent supervisor delegation requires a separate domain approval service. No payment API is called. The database record is the source of truth for this demonstration. Real payments require provider idempotency keys, an outbox and reconciliation.

![Harbor support asking for a decision on a simulated 1200-cent refund.](https://arvadio.github.io/support-review.png)

For deployment use [the HTTPS guide](https://arvadio.github.io/production/). If a restart loses a chat, compare the two database paths and identity before trying again. [Troubleshoot history](https://arvadio.github.io/troubleshooting/). Stop the app before removing your test folder.

## Three examples to try

1. Create a ticket with a distinctive subject and reopen it after refreshing.
2. Restart using the same database and check that the thread ID stays stable.
3. Run the supplied isolation test with two identities before moving beyond localhost.
