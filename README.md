<p align="center">
  <img
    src="https://raw.githubusercontent.com/arvadio/arvadio/main/website/public/arvadio-banner.png"
    alt="Arvadio — Build beyond the prototype."
    width="100%"
  />
</p>

<h1 align="center">Arvadio</h1>
<p align="center">
  <strong>Turn a Python function, LangChain model or LangGraph workflow into a chat app.</strong><br>
  Stream replies, explore charts and pause for a human decision in a bundled React client.
</p>
<p align="center">
  <a href="https://pypi.org/project/arvadio/"><img alt="Arvadio on PyPI" src="https://img.shields.io/pypi/v/arvadio?color=7755ed&amp;label=PyPI"></a>
  <a href="https://arvadio.github.io/installation/"><img alt="Supported Python versions" src="https://img.shields.io/pypi/pyversions/arvadio?color=7755ed"></a>
  <a href="https://github.com/arvadio/arvadio/actions/workflows/check.yml"><img alt="Build and tests" src="https://github.com/arvadio/arvadio/actions/workflows/check.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/arvadio/arvadio/blob/main/LICENSE"><img alt="Apache 2.0" src="https://img.shields.io/badge/license-Apache_2.0-7755ed"></a>
</p>
<p align="center">
  <a href="https://arvadio.github.io/"><strong>Live demos</strong></a> ·
  <a href="https://arvadio.github.io/quickstart/">Quickstart</a> ·
  <a href="https://arvadio.github.io/reference/">Python API</a> ·
  <a href="https://arvadio.github.io/conversations.zip">Download examples</a> ·
  <a href="https://github.com/arvadio/arvadio/blob/main/CONTRIBUTING.md">Contribute</a>
</p>

<p align="center">
  <a href="https://arvadio.github.io/new-chat.png"><img width="960" src="https://arvadio.github.io/new-chat.png" alt="Pulse in Arvadio before the first message, showing the sidebar, composer and suggested question"></a>
</p>

## From a slow search to a team update

> “Search felt slow after 9. Can you chart p95 and tell me if it recovered?”

Pulse plots nine samples. When the engineer asks for a team update, the same conversation switches to a short incident summary.

<p align="center">
  <a href="https://arvadio.github.io/pulse.png"><img width="840" src="https://arvadio.github.io/pulse.gif" alt="Pulse plots the search latency spike and drafts an update as p95 returns to 186 ms."></a>
</p>
<p align="center"><a href="https://arvadio.github.io/pulse.png">Still image</a> · <a href="https://github.com/arvadio/arvadio/blob/main/examples/conversations/pulse.py">View pulse.py</a> · <a href="https://arvadio.github.io/interactive/">Interactive responses</a></p>

## Run the conversations locally

Install with Python 3.11–3.14. The package includes FastAPI and the browser client. All three recordings use offline examples with fixed sample data.

```bash
pip install arvadio
```

Or in a uv project

```bash
uv add arvadio
```

[Download and extract the three scripts](https://arvadio.github.io/conversations.zip). From the extracted folder, run one app at a time. Select the suggested question to start. Press Ctrl+C to stop.

```bash
arvadio run pulse.py
```

With uv, use `uv run arvadio run pulse.py`. Replace the filename with either example below.

<table>
<tr>
<td width="50%" valign="top">
<h3>Coordinate an interview</h3>
<p>“Can you find 45 minutes for Maya’s portfolio interview?”</p>
<a href="https://arvadio.github.io/studio.png"><img src="https://arvadio.github.io/studio.png" width="100%" alt="A LangGraph interview scheduler waiting for a time slot"></a>
<p>Pick Wednesday in London. LangGraph resumes the paused conversation and drafts an invitation with both local times. No email is sent.</p>
<a href="https://github.com/arvadio/arvadio/blob/main/examples/conversations/studio.py"><code>studio.py</code></a> · <a href="https://arvadio.github.io/workflows/">Human decisions</a>
</td>
<td width="50%" valign="top">
<h3>Plan a Kyoto stopover</h3>
<p>“I have four hours in Kyoto before my 2 pm train. Can I fit in a garden and lunch?”</p>
<a href="https://arvadio.github.io/kyoto.png"><img src="https://arvadio.github.io/kyoto.png" width="100%" alt="A timed Kyoto itinerary rendered as a Markdown table"></a>
<p>Ask “What if it rains?” A Python function swaps the garden for a museum while keeping the 1:15 pm luggage pickup.</p>
<a href="https://github.com/arvadio/arvadio/blob/main/examples/conversations/kyoto.py"><code>kyoto.py</code></a> · <a href="https://arvadio.github.io/quickstart/">Plain Python</a>
</td>
</tr>
</table>

<details>
<summary><strong>Watch the interview scheduling conversation</strong></summary>
<p align="center"><img width="840" src="https://arvadio.github.io/studio.gif" alt="Choosing a time for Maya and reviewing the draft invitation"></p>
</details>

<details>
<summary><strong>Watch the Kyoto planner adapt to rain</strong></summary>
<p align="center"><img width="840" src="https://arvadio.github.io/kyoto.gif" alt="Switching from a garden visit to an indoor itinerary"></p>
</details>

## What happened under load?

<table>
<tr><th>Duration</th><th>Chat cycles</th><th>HTTP requests</th><th>Recorded failures</th><th>Request p95</th></tr>
<tr><td align="center"><strong>2 hours</strong></td><td align="center">26,058</td><td align="center">130,290</td><td align="center">0</td><td align="center">590 ms</td></tr>
</table>

32 simulated users shared one host with Nginx, PostgreSQL, two API processes and two workers. Complete synthetic streams took 1.5 seconds at p95. Live model and tool latency will vary. [Read the test setup, earlier failures and recovery results](https://arvadio.github.io/operations/#postgresql-load-and-recovery-exercise).

## Build your own app

<details>
<summary><strong>Start with a single Python function</strong></summary>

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

</details>

### Connect an existing workflow

If `main.py` exports a compiled LangGraph graph or a LangChain runnable, replace the example in `app.py` with this.

```python
import arvadio
from main import app

arvadio.serve(app, title="Support desk")
```

Keep your existing checkpointer. For [personal SQLite history](https://arvadio.github.io/memory/savers/), run locally. For shared projects, [scope access to authenticated users](https://arvadio.github.io/production/). A temporary link gives its holder access to your app and tools.

### Add interactive replies

For a tool-capable chat model use `arvadio.serve(llm, generative_ui="components")`. For a graph, wrap the model in the final node’s module before compiling.

```python
import arvadio
from models import llm

model = arvadio.ui(llm)

def chat(state):
    return {"messages": [model.invoke(state["messages"])]}
```

[Compile the graph](https://arvadio.github.io/first-graph/#interactive-tools) and call `arvadio.serve(app, generative_ui="components")`. The node inherits the mode. Keep the complete message so controls survive. A valid response uses one model call. A rejected display tool can trigger a text retry. Choose `"full"` for motion and [custom browser apps](https://arvadio.github.io/interactive/#custom-apps).

### Beyond built-in controls

```python
arvadio.serve(model, generative_ui="full")
```

Ask for a draggable seating plan, a canvas simulation or a flashcard trainer. The model can supply its own HTML, CSS and JavaScript. Review the source and choose **Run preview** to start it in a sandboxed frame. Use **Stop preview** to discard its local state. Keep secrets out of generated apps. Choose components mode for shared deployments where generated scripts are inappropriate.

<details>
<summary><strong>Compare Arvadio with other UI frameworks</strong></summary>

| Start with | When your project needs |
| --- | --- |
| **Arvadio** | A ready-made chat client for Python, graph checkpoints, streaming, human approvals and tool activity in one package |
| Streamlit | A Python dashboard that mixes chat, filters and custom layouts |
| Gradio | A model demo centered on adjustable inputs, images or audio |
| Chainlit | A chat experience driven by lifecycle hooks and custom actions |
| FastAPI and React | Full ownership of routes, client state and the product design |

[Compare more frameworks](https://arvadio.github.io/#which-framework-fits-your-project) · [Upload PDFs](https://arvadio.github.io/langchain/uploads/) · [Pause for approval](https://arvadio.github.io/workflows/) · [Customize the client](https://arvadio.github.io/customize/)

</details>

## Troubleshooting and development

If your model returns code instead of a widget, [trace the model call and graph state](https://arvadio.github.io/diagnostics/). The fixes for missing UI schema versions and nested provider streaming errors ship in 0.11.0.

[How streaming works](https://arvadio.github.io/runtime/) · [Python options](https://arvadio.github.io/api-internals/) · [Component catalog](https://arvadio.github.io/components/)

- Run `arvadio docs errors` for [error codes](https://arvadio.github.io/errors/) or `arvadio docs --export arvadio.md` for an offline assistant guide.
- Use `arvadio run app.py --share` for a temporary demo. An unverified Cloudflare address may still be waiting for DNS. [Sharing and shutdown](https://arvadio.github.io/cli/#cloudflare)
- [Test a change locally](https://github.com/arvadio/arvadio/blob/main/CONTRIBUTING.md) · [Release notes](https://github.com/arvadio/arvadio/blob/main/CHANGELOG.md) · [Apache 2.0 license](https://github.com/arvadio/arvadio/blob/main/LICENSE)
