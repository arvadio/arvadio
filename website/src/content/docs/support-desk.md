---
title: Build a support desk with approvals
description: Follow a test refund through LangGraph state, checkpoint recovery, role checks and an idempotent ledger.
---
**20 minutes · Python 3.12 · no paid API**. First learn the interrupt locally. Then use the mounted reference to test login, reboot and repeated decisions.

## Save a decision across restarts

Install `python -m pip install "arvadio[sqlite]==0.11.1"` or `uv add "arvadio[sqlite]==0.11.1"`. Save both files in an empty folder.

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

![A pending shipping refund in the local Order review app](/review-chat.png)

LangGraph re-enters the node when you resume. Put irreversible operations after the interrupt and use a business key. This local demo has no identity check and performs no refund.

## Exercise the mounted project

[Download the standalone support desk](/support-desk.zip) and extract it into an empty directory. Open the folder containing `compose.yaml`. These tests run against the installed package with a simulated identity. You can skip Docker and the login provider for this step.

```bash
uv venv
uv pip install "arvadio[sqlite,oidc]==0.11.1" pytest httpx
uv run --no-sync python -m pytest tests/test_company.py tests/test_operations.py
```

With pip, activate a virtual environment, run `python -m pip install "arvadio[sqlite,oidc]==0.11.1" pytest httpx` then `python -m pytest tests/test_company.py tests/test_operations.py`. See the included README for the Docker setup and gateway configuration.

The test identity owns A104. The workflow reads only that tenant and customer, pauses for a manager, then writes a simulated refund once. The same owner needs both roles. Independent supervisor delegation requires a separate domain approval service. No payment API is called. The database record is the source of truth for this demonstration. Real payments require provider idempotency keys, an outbox and reconciliation.

![Harbor support asking for a decision on a simulated 1200-cent refund.](/support-review.png)

For deployment use [the HTTPS guide](/production/). If a restart loses a chat, compare the two database paths and identity before trying again. [Troubleshoot history](/troubleshooting/). Stop the app before removing your test folder.

## Three examples to try

1. Create a ticket with a distinctive subject and reopen it after refreshing.
2. Restart using the same database and check that the thread ID stays stable.
3. Run the supplied isolation test with two identities before moving beyond localhost.
