# Arvadio — AI Agent Development Toolkit

**Build beyond the prototype.** Run your Python agent in a local playground. Follow its tool calls, interrupt a reply, inspect a failed step and resume a paused LangGraph workflow. Keep your existing model, graph and application infrastructure.

[Documentation](https://arvadio.github.io/overview/) · [Examples](https://arvadio.github.io/examples/) · [PyPI](https://pypi.org/project/arvadio/) · [Report an issue](https://github.com/arvadio/arvadio/issues/new/choose)

## Quickstart

Use Python 3.11–3.14. The wheel includes the React client and FastAPI server. Choose one install command.

```bash
pip install arvadio
```

```bash
uv add arvadio
```

Save this as `app.py`. A suggestion sends the same text you would type. Start without a model key so you can verify the whole round trip.

```python
import arvadio

orders = {"A104": "Packed", "B225": "In transit"}

def track(message: str) -> str:
    order_id = message.strip().upper()
    return orders.get(order_id, "Check the order ID on your receipt.")

arvadio.serve(track, title="Order lookup", suggestions=["A104", "B225"])
```

Run `arvadio run app.py --no-share` or `uv run arvadio run app.py --no-share`. Open the local URL and type `a104`. Expect **Packed**. Type `Z999` to check the missing-order reply.

### Connect an existing workflow

If `main.py` exports a compiled LangGraph graph or a LangChain runnable, replace the example in `app.py` with this.

```python
import arvadio
from main import app

arvadio.serve(app, title="Support desk")
```

Keep your existing checkpointer. For [personal SQLite history](https://arvadio.github.io/memory/savers/), run locally. For shared projects, [scope access to authenticated users](https://arvadio.github.io/production/). A temporary link gives its holder access to your app and tools.

### Choose a starting point

| What you already have | What to try first |
| --- | --- |
| A Python function | [Check a complete request locally](https://arvadio.github.io/quickstart/) |
| A runnable or compiled agent | [Keep your existing entry point](https://arvadio.github.io/quickstart/existing/) |
| A model account | [Stream ChatOpenAI](https://arvadio.github.io/quickstart/openai/) or [choose a provider](https://arvadio.github.io/providers/) |
| A stateful workflow | [Test two independent threads](https://arvadio.github.io/quickstart/langgraph/) and [choose storage](https://arvadio.github.io/persistence/) |
| An answer that differs from the terminal | [Compare history, graph output and browser text](https://arvadio.github.io/debugging/streaming-history/) |

## What you can test

| Question | Try it |
| --- | --- |
| Did the answer finish after a disconnect? | [Stream a reply](https://arvadio.github.io/streaming/), reload, then compare the saved transcript. |
| Which messages reach the model? | [Start a second thread](https://arvadio.github.io/chat-history/) and inspect your checkpointer. |
| Can a person reject the next action? | [Pause a workflow](https://arvadio.github.io/workflows/) and reject a proposed change. |
| Can users adjust a result locally? | [Try an interactive response](https://arvadio.github.io/interactive/) and change an input. Model-generated results depend on tool support and valid arguments. |
| Where did execution fail? | Run locally with `--debug` and match the run ID to the [error guide](https://arvadio.github.io/errors/). |

## Trace a stock check locally

From a development checkout with Arvadio installed, run `arvadio run examples/warehouse.py --debug --no-share`. Ask **How many T12 units are available?** Open Developer trace and verify a single inventory lookup followed by one model call.

[![Warehouse stock check with the server stream and tool activity in Developer trace](https://arvadio.github.io/warehouse-trace.png)](https://arvadio.github.io/debugging/)

[Warehouse source](examples/warehouse.py) uses LangGraph and an offline LangChain fixture. The trace shown is from the development branch. No API key is required.

## Review a proposed interview time

The [interview scheduler](examples/conversations/studio.py) pauses before drafting an invitation. Choose Wednesday in London and check both local times when the graph resumes. The example uses fixture data and sends no email.

[![Interview scheduler showing a LangGraph approval](https://arvadio.github.io/studio.png)](https://arvadio.github.io/studio.png)

[Download the example apps](https://arvadio.github.io/conversations.zip) and run `arvadio run studio.py --no-share` from the extracted folder.

## Integrations and limits

Start with a Python function, LangChain runnable or compiled LangGraph graph. Check the [compatibility matrix](COMPATIBILITY.md) for supported input shapes and optional dependencies. A working chat model may still fail tool selection or produce invalid component data. See [development test evidence](docs/evidence/v3.md) for measured failures.

The playground defaults to local access. Keep production authentication, authorization and deployment in your infrastructure. Review [privacy](PRIVACY.md) and [load measurements](https://arvadio.github.io/benchmarks/) before sharing an app. The two-hour synthetic run covered 32 simulated users on one host. At 1,000 simulated users in a separate burst, the server rejected some requests.

## Documentation

[Python API](https://arvadio.github.io/api-internals/) · [Customization](https://arvadio.github.io/customize/) · [CLI](https://arvadio.github.io/cli/) · [HTTP and streaming](https://arvadio.github.io/protocol/)

## Contributing and support

[Set up a development environment](CONTRIBUTING.md) · [Get help](SUPPORT.md) · [Report a security concern privately](SECURITY.md) · [Changelog](CHANGELOG.md) · [Apache 2.0 license](LICENSE)

## Compare a workflow with its native run

On the development branch, Arvadio leaves system instructions to your agent. Generative UI defaults to off. To try interactive responses, follow the [graph integration](https://arvadio.github.io/interactive/#components-mode) and review the recommended prompt printed for your app. Run `arvadio prompt full` for the standard sandbox catalog. These commands are development features.

For a fair comparison, start both runs from copies of the same checkpoint and compare provider requests before judging answer quality. [Response parity and remaining validation](docs/evidence/parity.md) explains what the tests establish.
