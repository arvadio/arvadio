---
title: "Agents and tool calls"
description: Give a LangChain agent an order lookup tool and display progress and replies in an Arvadio chat interface.
---
Build a fulfillment assistant that looks up an order before answering. LangChain selects the tool, LangGraph retains context, and Arvadio shows the exchange and tool activity.

[Configure your provider](/providers/) first. Set `CHAT_MODEL` in the environment where you launch the server.

## 1. Build with LangChain

Save the workflow in `main.py`. If your project already exposes an equivalent component, keep your implementation and skip to the connection step.

```python title="main.py"
from os import environ
from langchain.chat_models import init_chat_model

model = init_chat_model(environ["CHAT_MODEL"])

from langchain.agents import create_agent
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver

orders = {"A104": "Packed, awaiting pickup", "B225": "Delivered"}

@tool
def order_status(order_id: str) -> str:
    """Look up the current shipping status for one order ID."""
    return orders.get(order_id.strip().upper(), "No order found")

agent = create_agent(
    model,
    tools=[order_status],
    system_prompt="Use order_status for every shipping question. Ask for an ID if missing.",
    checkpointer=InMemorySaver(),
)
```

Verify the data contract without paying for a model call.

```python
from main import order_status
assert order_status.invoke({"order_id": "A104"}) == "Packed, awaiting pickup"
```

## 2. Connect Arvadio

Create `app.py` in the same directory. This file owns the browser interface and imports the workflow.

```python title="app.py"
import arvadio
from main import agent

arvadio.serve(
    agent,
    title="Order support",
    description="Look up a shipment or ask a follow-up.",
    suggestions=["Where is order A104?", "Check order B225"],
    stream_nodes=["model"],
)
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

Ask `Where is order A104?`. Expand **Activity** to verify that order_status ran. Then ask `What about B225?` in the same thread. The second lookup should report delivery.

## Before deployment

Use a model that supports tool calling. Replace the sample dictionary with an authorized lookup scoped to the current account. Keep permission checks in the tool. Use a durable saver for restart recovery. Review [human approvals](/workflows/) before allowing the agent to change an order.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)
