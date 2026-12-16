---
title: Build your first chat app
description: Run a local order lookup in one Python file, test it in the browser and connect an existing LangChain or LangGraph workflow.
---
Build a chat that answers “Where is my order?” from two sample records. You'll see exactly what passes from the chat box to your function and back. No model account, API key or Node installation is needed.

## 1. Install Arvadio

Use Python 3.11–3.14 in a new folder. If you already [installed Arvadio](/installation/), skip to step 2.

With a Python environment active, run `pip install arvadio`. With uv, run `uv init --bare` in an empty folder and then `uv add arvadio`. Skip initialization inside an existing uv project.

## 2. Save one file

The function receives a string when you send a message. It removes extra spaces and normalizes the ID so `a104` and `A104` find the same record. The returned text becomes the assistant's reply.

```python title="app.py"
import arvadio

orders = {"A104": "Packed", "B225": "In transit"}

def track(message: str) -> str:
    order_id = message.strip().upper()
    return orders.get(order_id, "Check the order ID on your receipt.")

arvadio.serve(track, title="Order lookup", suggestions=["A104", "B225"])
```

## 3. Start the chat

In the folder containing `app.py`, run one command using the environment you chose above.

```bash title="pip environment"
arvadio run app.py --no-share
```

```bash title="uv project"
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

A plain function sees the latest message. For free-form questions like “Where is B225?”, try [the LangGraph shipment example](/examples/). For follow-up questions that refer to earlier messages, add a [checkpointer](/memory/savers/). Before using real customer data, check that the signed-in customer can access each requested order.

[Build a LangChain workflow](/first-chain/) · [Build a graph](/first-graph/) · [Troubleshoot startup](/troubleshooting/)
