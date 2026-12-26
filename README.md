# Arvadio

**Build beyond the prototype.**

Arvadio is an AI Agent Development Toolkit for Python. Open your agent in a local chat, watch a tool run, and inspect the step where a reply stalled. Bring a Python function, a LangChain runnable or a compiled LangGraph workflow. The wheel includes the React client and FastAPI server.

[Quickstart](https://arvadio.github.io/quickstart/) · [Documentation](https://arvadio.github.io/overview/) · [Examples](https://arvadio.github.io/examples/) · [PyPI 0.11.1](https://pypi.org/project/arvadio/0.11.1/) · [GitHub](https://github.com/arvadio/arvadio)

[![A warehouse stock check showing the answer, tool call and stream timings in Developer trace](https://arvadio.github.io/warehouse-trace.png)](https://arvadio.github.io/debugging/)

The [warehouse example](https://github.com/arvadio/arvadio/blob/main/examples/warehouse.py) checks inventory through a LangGraph node and streams a reply from an offline model fixture. The trace shows one lookup and one model call.

## Run your first chat

Use Python 3.11–3.14. Choose one installation command.

```bash
pip install arvadio
```

```bash
uv add arvadio
```

Save this as `app.py`. It runs without an API key or Node.js.

```python
import arvadio

orders = {"A104": "Packed", "B225": "In transit"}

def track(message: str) -> str:
    order_id = message.strip().upper()
    return orders.get(order_id, "Check the order ID on your receipt.")

arvadio.serve(track, title="Order lookup", suggestions=["A104", "B225"])
```

```bash
arvadio run app.py --no-share
```

Using uv? Run `uv run arvadio run app.py --no-share`. Open the local URL and enter **a104**. You should see **Packed**. Try **Z999** to check the missing-order response.

## Connect an existing agent

If your `main.py` exports a compiled graph or runnable named `app`, replace the example in `app.py` with these three lines.

```python
import arvadio
from main import app

arvadio.serve(app, stream=True, threads=True)
```

Keep your graph, model settings and checkpointer in `main.py`. Guard any terminal input loop with `if __name__ == "__main__":` so importing the module does not start another conversation.

| What you want to check | Where to start |
| --- | --- |
| Does the graph remember a follow-up? | [Run a two-thread example](https://arvadio.github.io/quickstart/langgraph/) or [reopen SQLite history](https://arvadio.github.io/chat-history/). |
| Why did the answer arrive all at once? | [Compare provider chunks, graph events and browser updates](https://arvadio.github.io/streaming/). |
| Which tool failed? | Start with `--debug` on loopback and [inspect the failed run](https://arvadio.github.io/debugging/). |
| Can a reviewer stop a write? | [Pause before a business action](https://arvadio.github.io/workflows/) and test both approval and rejection. |
| How does my agent receive a PDF? | [Map uploaded bytes into your own retrieval pipeline](https://arvadio.github.io/langchain/uploads/). |
| How do I change the interface? | [Customize the welcome screen, layout and theme](https://arvadio.github.io/customize/). |

## Add interactive responses

Generative UI is off by default. For a tool-capable LangChain chat model exported as `llm`, try the following launcher.

```python
import arvadio
from main import llm

arvadio.serve(llm, generative_ui="components")
```

Ask for a table of two products with known stock counts. Check the values and filter the rows. A model may choose text or return incorrect data. Use [application checks](https://arvadio.github.io/interactive/#verify-display-data-against-a-trusted-source) to verify records before display.

For a compiled graph, [wrap the model inside its node](https://arvadio.github.io/generative-ui/langgraph/) and return the complete assistant message. Full mode can offer [sandboxed HTML apps](https://arvadio.github.io/generative-ui/custom-apps/). Treat generated code as untrusted.

## Upgrading to 0.11.1

```bash
python -m pip install --upgrade arvadio==0.11.1
arvadio --version
```

With uv, run `uv add arvadio==0.11.1` and `uv run arvadio --version`. Restart your server after upgrading.

- Arvadio leaves system instructions to your agent. Run `arvadio prompt components` or `arvadio prompt full` to review optional guidance.
- A text-only retry after a rejected display requires explicit opt-in. Review the [migration guide](https://arvadio.github.io/versions/) before enabling another provider request.
- Custom SSE clients should preserve event IDs and handle replacement snapshots. See the [protocol](https://arvadio.github.io/protocol/).

## Before sharing

Keep personal checkpoints and debug traces on loopback. Anyone with a working share link may be able to run your tools. Enforce authorization in the service that owns each action.

[Compatibility](https://arvadio.github.io/compatibility/) · [Model evaluation](https://arvadio.github.io/generative-ui/compatibility/) · [Benchmarks and limitations](https://arvadio.github.io/benchmarks/) · [Python API](https://arvadio.github.io/reference/) · [CLI](https://arvadio.github.io/cli/)

## Contribute

[Contributor guide](https://github.com/arvadio/arvadio/blob/main/CONTRIBUTING.md) · [Report a bug](https://github.com/arvadio/arvadio/issues/new/choose) · [Security policy](https://github.com/arvadio/arvadio/security/policy) · [Changelog](https://github.com/arvadio/arvadio/blob/main/CHANGELOG.md) · [Apache 2.0](https://github.com/arvadio/arvadio/blob/main/LICENSE)
