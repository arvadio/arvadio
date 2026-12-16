<p align="center">
  <img
    src="https://raw.githubusercontent.com/arvadio/arvadio/main/website/public/arvadio-banner.png"
    alt="Arvadio — Build beyond the prototype."
    width="100%"
  />
</p>

# Arvadio

Turn a Python function, LangChain runnable or LangGraph workflow into a chat app. Arvadio serves a React interface from FastAPI, streams replies, and lets people return to conversations or respond to a paused workflow. Your Python code decides what the assistant can do.

[![PyPI](https://img.shields.io/pypi/v/arvadio)](https://pypi.org/project/arvadio/)
[![Tests](https://github.com/arvadio/arvadio/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/arvadio/arvadio/actions/workflows/check.yml)
[Documentation](https://arvadio.github.io/) · [Live example](https://arvadio.github.io/examples/) · [API reference](https://arvadio.github.io/reference/) · [Contribute](https://github.com/arvadio/arvadio/blob/main/CONTRIBUTING.md)

## Run your first chat

Use Python 3.11–3.14. The package includes the browser client. This example runs locally without a model, API key or Node.js.

In an activated Python environment, run

```bash
pip install arvadio
```

Or, in a uv project, run

```bash
uv add arvadio
```

Save this as `app.py`.

```python
import arvadio

orders = {"A104": "Packed", "B225": "In transit"}

def track(message: str) -> str:
    order_id = message.strip().upper()
    return orders.get(order_id, "Check the order ID on your receipt.")

arvadio.serve(track, title="Dispatch", suggestions=["A104", "B225"])
```

```bash
arvadio run app.py --no-share
```

Using uv? Run `uv run arvadio run app.py --no-share`. Open [localhost](http://127.0.0.1:8501/) if your browser doesn't open automatically. Select **A104** to see **Packed**, then try an unknown ID. Press Ctrl+C in the terminal to stop.

The function receives the latest message. For questions like “When will **that order** arrive?”, use a graph with a checkpointer to preserve context between turns.

[Download the LangGraph version](https://arvadio.github.io/dispatch.zip) · [Follow the walkthrough](https://arvadio.github.io/examples/)

![Dispatch answering two shipment questions in the same conversation](https://raw.githubusercontent.com/arvadio/arvadio/main/website/src/assets/dispatch.png)

## Interactive tools on GitHub main

**PyPI 0.9.0 does not accept `generative_ui` or `ui_model`.** Choose one install command in a separate environment for these examples.

```bash
python -m pip install -U "arvadio @ git+https://github.com/arvadio/arvadio.git@main"
```

```bash
uv add "arvadio @ git+https://github.com/arvadio/arvadio.git@main"
```

In a LangGraph node, return `{"messages": [arvadio.invoke_ui(llm, state["messages"], mode="components")]}`. Serve the compiled graph with `arvadio.serve(app, generative_ui="components")`. The graph's own model can now produce the widget. For manual routing use `llm.bind_tools(arvadio.get_tools(mode="full"))` and match the server mode. [Tool routing and history](https://arvadio.github.io/first-graph/#interactive-tools) · [Source API](https://arvadio.github.io/signatures.md) · [Published API](https://arvadio.github.io/releases/0.9.0/signatures.md)

From a [development checkout](https://github.com/arvadio/arvadio/blob/main/CONTRIBUTING.md), run `arvadio run examples/interactive.py --no-share`. Ask for a loan calculator, move a slider or submit a sample form. The fixture needs no API key. For your own tool-capable model, use `arvadio.serve(model, generative_ui="components")`. This option is newer than PyPI 0.9.0. [Try the calculator and read the integration guide](https://arvadio.github.io/interactive/).

## Bring an existing workflow

If `main.py` exports your compiled LangGraph app as `app`, add `ui.py` alongside it. Keep the graph, model configuration, tools and database connection in `main.py`. Put any terminal input loop behind `if __name__ == "__main__":` so importing the graph doesn't start it.

```python
import arvadio
from main import app

arvadio.serve(app, title="Support desk", description="How can we help?")
```

Run `arvadio run ui.py --no-share` or `uv run arvadio run ui.py --no-share`. For a LangChain runnable that takes text, pass the runnable directly. If your workflow expects custom fields, see [mapping inputs and outputs](https://arvadio.github.io/langgraph/state/).

### Where are my earlier chats?

Your checkpointer saves graph state. Arvadio tracks the conversations shown in the sidebar separately. For a **private, single-user** SQLite project where `main.py` exports the original connection as `conn`, use the following `ui.py`.

```python
import arvadio
from main import app, conn

arvadio.serve(app, db=conn, title="My chats")
```

Start from the directory containing the original database if its path is relative. With other supported savers, see [discover existing threads](https://arvadio.github.io/chat-history/). An in-memory saver loses state when the process exits. Anyone who can reach personal history can read its discoverable conversations. Keep this mode local.

## Choose your next step

| I want to… | Guide |
| --- | --- |
| Connect a model or use my own endpoint | [Providers](https://arvadio.github.io/providers/) |
| Call tools and ask for approval | [Support desk with a simulated refund](https://arvadio.github.io/support-desk/) |
| Pass uploaded PDFs to my retrieval pipeline | [Uploads](https://arvadio.github.io/langchain/uploads/) |
| Mount chat inside an existing FastAPI app | [ASGI integration](https://arvadio.github.io/deployment/) |
| Build my own client | [HTTP and streaming protocol](https://arvadio.github.io/protocol/) |
| Diagnose a stopped response | [Error reference](https://arvadio.github.io/errors/) |

## Before you share an app

Version 0.9 starts on localhost. On 0.8.0, use `--no-share` to disable automatic sharing. Use sample data for temporary demos. Before connecting real orders, authenticate users and check access to each order in your lookup code.

For a hosted app, start with [one host behind HTTPS](https://arvadio.github.io/production/). Supply your identity provider, authorization rules and persistent storage. Test [recovery](https://arvadio.github.io/operations/) before accepting traffic. The local run coordinator doesn't support independent hosts.

## Help and contributions

[Report a problem](https://github.com/arvadio/arvadio/blob/main/SUPPORT.md) or [send a private security report](https://github.com/arvadio/arvadio/blob/main/SECURITY.md). To improve an example, fix a bug or change the interface, [choose a contributor setup](https://github.com/arvadio/arvadio/blob/main/CONTRIBUTING.md).

[Changelog](https://github.com/arvadio/arvadio/blob/main/CHANGELOG.md) · [Apache-2.0](https://github.com/arvadio/arvadio/blob/main/LICENSE) · [Third-party notices](https://github.com/arvadio/arvadio/blob/main/THIRD_PARTY_NOTICES.md) · [Brand use](https://github.com/arvadio/arvadio/blob/main/TRADEMARKS.md)

## Run API replicas and workers

The source tree includes a PostgreSQL queue for authenticated ASGI deployments. Install with `pip install '.[postgres,oidc]'` from a checkout. The [runbook service](examples/cluster/service.py) shows how to authenticate a request and check membership again when a worker picks it up. Use one dedicated database per application and a shared durable saver for graph state.

Read the [cluster guide](https://arvadio.github.io/distributed/) before scaling out. It covers retry safety, the Kubernetes template and the local failover and load experiments. This feature is absent from the 0.9.0 wheel.
