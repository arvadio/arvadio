---
title: Build a support desk with approvals
description: Follow a test refund through LangGraph state, checkpoint recovery, role checks and an idempotent ledger.
---
**20 minutes · source checkout · Python 3.12 · no paid API**. First learn the interrupt locally. Then use the mounted reference to test login, reboot and repeated decisions.

## Save a decision across restarts

Install `python -m pip install "arvadio[sqlite]==0.8.0"` or `uv add "arvadio[sqlite]==0.8.0"`. Save both files in an empty folder.

```python title="main.py"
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

```python title="app.py"
from main import graph
import arvadio

arvadio.serve(graph, share=False, storage="sidebar.sqlite", title="Order review")
```

Run `arvadio run app.py --no-share` or `uv run arvadio run app.py --no-share`. Type `Return A104`, stop with Ctrl+C at the decision, restart on the same port and reopen the chat in the same browser. Choose **Reject**. Expect **Declined**. Send another request to continue the same thread.

```text
Human message → review node → checkpoint holds pending question
Restart → load same thread → decision → review reruns → assistant reply
```

LangGraph re-enters the node when you resume. Put irreversible operations after the interrupt and use a business key. This local demo has no identity check and performs no refund.

## Exercise the mounted project

[Download the 0.9 reference files](/support-desk.zip) or use [the complete repository](https://github.com/arvadio/arvadio/tree/main/examples/company). The archive contains the service, tests, dependency list, environment template and deployment recipe. Overlay it on the matching source checkout.

```bash
uv venv
uv pip install -e '.[dev,oidc]'
uv run --no-sync python -m pytest tests/test_company.py tests/test_operations.py
```

With pip, activate a virtual environment, run `python -m pip install -e '.[dev,oidc]'` then `python -m pytest tests/test_company.py tests/test_operations.py`.

The test identity owns A104. The workflow reads only that tenant and customer, pauses for a manager, then writes a simulated refund once. The same owner needs both roles. Independent supervisor delegation requires a separate domain approval service. No payment API is called. The database record is the source of truth for this demonstration. Real payments require provider idempotency keys, an outbox and reconciliation.

![Harbor support asking for a decision on a simulated 1200-cent refund.](/support-review.png)

For deployment use [the HTTPS guide](/production/). If a restart loses a chat, compare the two database paths and identity before trying again. [Troubleshoot history](/troubleshooting/). Stop the app before removing your test folder.
