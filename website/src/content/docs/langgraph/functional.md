---
title: "Functional API"
description: Build an inventory lookup with the LangGraph Functional API and run it in an Arvadio chat window.
---
Use tasks to normalize vendor part numbers before searching an inventory catalog.

This example runs locally without a model account.

## 1. Build with LangGraph

Save this as `main.py`.

```python title="main.py"
import re
from langgraph.func import entrypoint, task

@task
def normalize(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", text.upper())

@entrypoint()
def catalog(text: str) -> dict:
    sku = normalize(text).result()
    stock = {"CB104": 12, "ST208": 0}
    answer = f"{stock[sku]} units available" if sku in stock else "Unknown SKU"
    return {"request": text, "answer": answer}

def history(state):
    return [("user", state["request"]), ("assistant", state["answer"])]
```



## 2. Display the inventory result

The entrypoint accepts a SKU string. Use `history_mapper` to present the saved result as a conversation. Save `app.py` beside `main.py`.

```python title="app.py"
import arvadio
from main import catalog, history

arvadio.serve(catalog, input_mapper=str, history_mapper=history,
              title="Inventory lookup", suggestions=["CB-104", "ST 208"])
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

Enter `CB-104`, then `ST 208`. Check that the out-of-stock result stays distinct from an unknown SKU.

## Before deployment

Keep unique identifiers intact when adapting this to your own catalog. This entrypoint handles one independent request at a time. Put side effects in idempotent tasks when enabling durable replay.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)

## Three examples to try

1. Look up CB-104. Check for 12 available units.
2. Try ST 208. Confirm that a space survives the lookup.
3. Submit an unknown catalog number. Distinguish a missing record from a product with zero stock.
