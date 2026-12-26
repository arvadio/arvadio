---
title: "Persistence and storage"
description: "Decide where to store UI history, graph checkpoints and facts shared across conversations."
---
Decide where to store UI history, graph checkpoints and facts shared across conversations.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import arvadio

def lookup(order):
    status = {"A104": "Packed", "B225": "In transit"}
    return status.get(order.strip().upper(), "Order not found.")

arvadio.serve(lookup, history="browser", storage="orders-ui.sqlite3")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send **A104**, stop the server and start it again in the same folder. Use the original browser profile and address. Reopen the order and check the saved answer.

## How it works

Arvadio storage tracks conversation metadata and execution state. A plain function receives the current input. Saving the transcript does not give that function memory. A compiled graph uses its own checkpointer for resumable state. A LangGraph store is a separate location for longer-lived application data.

Use `storage=":memory:"` for disposable UI storage. For old checkpoints, use [personal history](/chat-history/) with your existing connection. `thread_ids` supplies IDs and `history_mapper` maps nonstandard graph state into visible turns.

## If it fails

A new empty file often means a changed working directory. Resolve the path before reopening. Do not delete a database to fix a missing sidebar. Check independent retention policies for UI records, source documents and graph checkpoints.

## Next steps

[Saver choices](/memory/savers/) · [Async databases](/memory/async/) · [Private sharing](/sharing/)
