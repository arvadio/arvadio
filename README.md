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

> **Two-hour load test** · **26,058 conversations** · **130,290 requests** · **0 recorded failures**
> 32 simulated users on one host with a synthetic reply. Request p95 was 590 ms and complete streaming p95 was 1.5 s. [Workload, earlier failures and limits](https://arvadio.github.io/operations/#postgresql-load-and-recovery-exercise)

## Three projects you can run

[Try the interactive previews](https://arvadio.github.io/) or open the screenshots below. Each one comes from a running Arvadio project using sample records.

| [Dispatch · Track an order](https://arvadio.github.io/examples/#dispatch--order-tracking) | [Customer support · Review a refund](https://arvadio.github.io/support-desk/) |
| --- | --- |
| Ask about B225 and check the carrier update. An unknown ID returns a correction prompt. | Pause a $12 shipping refund, restart the app and resume the decision from a SQLite checkpoint. |
| ![Dispatch tracking three shipments](https://raw.githubusercontent.com/arvadio/arvadio/main/website/public/dispatch-chat.png) | ![A pending refund decision](https://raw.githubusercontent.com/arvadio/arvadio/main/website/public/review-chat.png) |

### Meridian · Explore a year of sales

![Meridian filtering a year of revenue in an Arvadio chat](https://raw.githubusercontent.com/arvadio/arvadio/main/website/public/meridian.gif)

[Download Meridian](https://arvadio.github.io/meridian.zip) and extract both files. After installation run `arvadio run graph_ui.py` in that folder. Select **Show revenue trends**, filter to December, then ask for a loan calculator. This [offline walkthrough](https://arvadio.github.io/meridian/) uses fixed sample data.

## Install and run

Use Python 3.11–3.14. The wheel includes the frontend. Choose one command in your Python environment.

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

Run `arvadio run app.py` or `uv run arvadio run app.py`. Open the local URL and type `a104`. Expect **Packed**. Type `Z999` to check the missing-order reply.

## Connect the code you already have

If `main.py` exports a compiled LangGraph graph or a LangChain runnable, replace the example in `app.py` with this.

```python
import arvadio
from main import app

arvadio.serve(app, title="Support desk")
```

Keep your existing checkpointer. For [personal SQLite history](https://arvadio.github.io/memory/savers/), run locally. For shared projects, [scope access to authenticated users](https://arvadio.github.io/production/). A temporary link gives its holder access to your app and tools.

### Add interactive replies in 0.10.1

For a tool-capable chat model use `arvadio.serve(llm, generative_ui="components")`. For a graph, wrap the model in the final node’s module before compiling.

```python
import arvadio
from models import llm

model = arvadio.ui(llm)

def chat(state):
    return {"messages": [model.invoke(state["messages"])]}
```

[Compile the graph](https://arvadio.github.io/first-graph/#interactive-tools) and call `arvadio.serve(app, generative_ui="components")`. The node inherits the mode. Keep the complete message so controls survive. A valid response uses one model call. A rejected display tool can trigger a text retry. Choose `"full"` for supported motion previews.

![Actual Arvadio chart with monthly KPIs and a filterable table](https://raw.githubusercontent.com/arvadio/arvadio/main/website/public/meridian.png)

## Which interface fits?

| Start with | When your project needs |
| --- | --- |
| **Arvadio** | A ready-made chat client for Python, graph checkpoints, streaming, human approvals and tool activity in one package |
| Streamlit | A Python dashboard that mixes chat, filters and custom layouts |
| Gradio | A model demo centered on adjustable inputs, images or audio |
| Chainlit | A chat experience driven by lifecycle hooks and custom actions |
| FastAPI and React | Full ownership of routes, client state and the product design |

[Compare more frameworks](https://arvadio.github.io/#which-framework-fits-your-project) · [Upload PDFs](https://arvadio.github.io/langchain/uploads/) · [Pause for approval](https://arvadio.github.io/workflows/) · [Customize the client](https://arvadio.github.io/customize/)

## What we measured

A two-hour single-machine run with 32 simulated users, Nginx, PostgreSQL, two API processes and two workers completed **26,058 chat cycles**. Across 130,290 requests there were zero recorded failures and the 95th percentile was 590 ms. Streaming alone had a 1.5 s p95. The test used a synthetic workload. Real model latency, tool costs and your deployment topology will change the results. [Review the conditions and earlier failed run](https://arvadio.github.io/operations/) before planning capacity.

## Troubleshooting and development

- Run `arvadio docs errors` for [error codes](https://arvadio.github.io/errors/) or `arvadio docs --export arvadio.md` for an offline assistant guide.
- Use `arvadio run app.py --share` for a temporary demo. An unverified Cloudflare address may still be waiting for DNS. [Sharing and shutdown](https://arvadio.github.io/cli/#cloudflare)
- [Test a change locally](https://github.com/arvadio/arvadio/blob/main/CONTRIBUTING.md) · [Release notes](https://github.com/arvadio/arvadio/blob/main/CHANGELOG.md) · [Apache 2.0 license](https://github.com/arvadio/arvadio/blob/main/LICENSE)
