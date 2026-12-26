---
title: "Tools and activity"
description: "Follow a read-only tool call from a user question to its result without opening up sensitive arguments."
---
Follow a read-only tool call from a user question to its result without opening up sensitive arguments.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import arvadio
from langchain_core.tools import tool

@tool
def stock(sku: str) -> str:
    """Look up stock for an exact product code."""
    return {"T12": "12 available"}.get(sku, "Unknown SKU")

def check(sku, config):
    return stock.invoke({"sku": sku.strip()}, config=config)

from langchain_core.runnables import RunnableLambda
arvadio.serve(RunnableLambda(check), show_tool_details=False)
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send **T12** and open Activity. Look for the stock call and the answer **12 available**. Send **X99** to see a successful lookup with no matching record.

## How it works

RunnableLambda forwards the invocation configuration to the tool. The callback records its start and finish. A tool can complete normally even if it finds no match. Keep `show_tool_details=False` when inputs may contain private data. `agent_names` labels steps. Use `redact` to sanitize displayed details.

## If it fails

If there is an answer but no tool event, check whether the call used the framework tool interface and received the active callbacks. A direct Python dictionary lookup emits no tool event.

## Next steps

[Approval gates](/workflows/) · [Tool failures](/debugging/tools-graphs/)
