![Arvadio — Build beyond the prototype.](https://raw.githubusercontent.com/arvadio/arvadio/main/website/public/arvadio-banner.png)

# Arvadio — Build beyond the prototype.

**Alpha** · APIs and operational behavior may change. Review access controls, persistence and execution limits before sharing.

[![Tests](https://github.com/arvadio/arvadio/actions/workflows/check.yml/badge.svg)](https://github.com/arvadio/arvadio/actions/workflows/check.yml)
![Python 3.11–3.14](https://img.shields.io/badge/python-3.11%E2%80%933.14-7854e8)

Arvadio turns a LangChain runnable or LangGraph workflow into a streaming chat application. Keep your model, tools and checkpointer in Python. Add a separate entry file for the interface. The Python package ships with the compiled React client.

[Documentation](https://arvadio.github.io/) · [Installation](https://arvadio.github.io/installation/) · [Try an example](https://arvadio.github.io/examples/) · [API](https://arvadio.github.io/reference/) · [Error codes](https://arvadio.github.io/errors/) · [AI documentation index](https://arvadio.github.io/llms.txt)

## Evaluate the framework

[Apache-2.0 from this development line](LICENSE) · [Notices](THIRD_PARTY_NOTICES.md) · [Brand use](TRADEMARKS.md) · [Security](SECURITY.md) · [Support](SUPPORT.md)

| Need | 0.9 Alpha scope |
| --- | --- |
| Run a private chat | Python workflow, bundled React client, FastAPI, streams and saved checkpoints |
| Integrate a product | [Mounted support service](examples/company/README.md), [identity and deployment](https://arvadio.github.io/production/), [HTTP contract](https://arvadio.github.io/protocol/) |
| Deliver to a client | [Handover guide](https://arvadio.github.io/clients/), [privacy](PRIVACY.md), [compatibility](COMPATIBILITY.md) |
| Plan capacity | [Architecture](ARCHITECTURE.md), [runbooks](https://arvadio.github.io/operations/), [roadmap](ROADMAP.md) |

Browser → HTTPS gateway → FastAPI → Arvadio → your workflow → your authorized tools and databases. Arvadio manages conversation metadata and delivery. The application supplies identity, permissions, graph state, provider credentials, billing, retention and recovery procedures. Multi-host orchestration remains experimental design work.

## Connect an existing project

If `main.py` already exports a compiled graph or chain called `app`, save this as `app.py` next to it.

```python
import arvadio
from main import app

arvadio.serve(
    app,
    share=False,
    title="Support desk",
    description="Check a shipment or review a customer request.",
    suggestions=["Track A104", "Check a return"],
)
```

## Install and run

Use Python 3.11–3.14. PyPI currently serves **0.8.0**. That version enables temporary sharing automatically. Use `--no-share` for private work. This branch targets **0.9 Alpha** and changes sharing to opt-in.

```bash
python -m pip install "arvadio==0.8.0"
arvadio run app.py --no-share
```

```bash
uv add "arvadio==0.8.0"
uv run arvadio run app.py --no-share
```

For an unpinned environment use `pip install arvadio` or `uv add arvadio`. Add the `agents` extra for LangChain agents, `sqlite` for SQLite checkpoints or both with `arvadio[agents,sqlite]`. Your model provider package is installed separately.

**0.9 development build** · Start privately with `arvadio run app.py --no-share`. Use `--share` only for a temporary demo with trusted recipients. [Sharing and privacy](https://arvadio.github.io/cli/).

New to Python AI apps? Start with [a LangChain translator](https://arvadio.github.io/first-chain/) or [a one-node LangGraph](https://arvadio.github.io/first-graph/). To handle PDFs in `main.py` without paths, see [file uploads and retrieval](https://arvadio.github.io/langchain/uploads/).

The default server opens [127.0.0.1:8501](http://127.0.0.1:8501). Use `--no-browser` on a remote host and Ctrl+C to stop. Node.js is only needed to work on frontend source.

## Start with a working example

[Download Dispatch](https://arvadio.github.io/dispatch.zip) or [try the interactive preview](https://arvadio.github.io/examples/). Dispatch looks up sample shipment records without calling a model API.

![Dispatch displaying two order lookups in one conversation](https://raw.githubusercontent.com/arvadio/arvadio/main/website/src/assets/dispatch.png)

### 1. Build a LangGraph workflow

Save this simplified version in `main.py`. It takes an order ID, looks up its status and returns an assistant message.

```python
from langgraph.graph import START, MessagesState, StateGraph

orders = {"A104": "Packed", "B225": "In transit"}

def lookup(state: MessagesState):
    order_id = state["messages"][-1].text.strip().upper()
    status = orders.get(order_id, "No shipment found")
    return {"messages": [("assistant", status)]}

builder = StateGraph(MessagesState)
builder.add_node("lookup", lookup)
builder.add_edge(START, "lookup")
app = builder.compile()
```

### 2. Connect Arvadio

Save this in `app.py`, start the server, then try both IDs.

```python
import arvadio
from main import app

arvadio.serve(app, title="Dispatch", suggestions=["A104", "B225"])
```

To handle real shipments, replace the sample dictionary with a customer-authorized lookup. Keep database credentials and access checks in your backend.

## Choose an integration

| Your application | Start here |
| --- | --- |
| Existing model or custom endpoint | [Provider configuration](https://arvadio.github.io/providers/) |
| Agent with tools | [Order support](https://arvadio.github.io/langchain/agents/) |
| Document search and retrieval | [Policy assistant](https://arvadio.github.io/langchain/rag/) |
| JSON or Pydantic response | [Ticket triage](https://arvadio.github.io/langchain/structured-output/) |
| Custom graph state | [Input and history mappers](https://arvadio.github.io/langgraph/state/) |
| Multi-step approvals | [Interrupt and resume](https://arvadio.github.io/workflows/) |
| Existing FastAPI infrastructure | [ASGI deployment](https://arvadio.github.io/deployment/) |

## Keep earlier conversations

Your graph's checkpointer supplies model memory. Arvadio stores the sidebar index separately. In-memory state expires on restart. For a dedicated personal database, pass the graph's connection explicitly.

```python
import arvadio
from main import app, conn

arvadio.serve(app, db=conn, title="My Chatbot")
```

Run from the original database directory. Use `history="local"` to discover threads directly from an attached saver. **Every browser reaching a personal history server can read its discoverable threads.** Use personal mode only on a private computer. [Read the database guide](https://arvadio.github.io/chat-history/).

## Operations

FastAPI serves the built client and streams responses over server-sent events. Reloading a tab can reconnect to running work. Cooperative stop, human decisions and checkpoint replay depend on the workflow.

- Use `arvadio run app.py --no-share --debug` on loopback to see file and function locations. Match the short run ID in the UI with the terminal.
- Check `/health` for liveness and `/ready` for readiness on 0.9. Verify the model and persistence layer separately.
- For shared deployments, add authentication, authorization, TLS, body limits and access controls. Browser-scoped sidebars do not authenticate users.
- Use a single worker for in-process jobs and cancellation. Configure durable storage, test restarts and disable proxy buffering for `/api/events`.

See [compatibility and limits](https://arvadio.github.io/compatibility/), [development and releases](CONTRIBUTING.md) and the [changelog](CHANGELOG.md).
