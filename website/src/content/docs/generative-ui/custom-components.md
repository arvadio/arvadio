---
title: "Register a custom component"
description: "Define an application-owned data contract and preview its renderer without calling a model."
---
Define an application-owned data contract and preview its renderer without calling a model.

## Try it locally

:::caution[Development branch]
This example targets the [source checkout](/versions/). PyPI 0.11.0 does not include these options.
:::

```python title="app.py"
import arvadio
from pydantic import BaseModel, Field

class Queue(BaseModel):
    count: int = Field(ge=0)

catalog = arvadio.ComponentRegistry().register(
    "support.queue", schema=Queue,
    render=lambda q: {"id": "waiting", "type": "text",
                      "props": {"text": f"{q.count} waiting"}},
    description="Number of tickets waiting", example={"count": 3},
)
def preview(question):
    view = catalog.preview("support.queue", {"count": 3})
    return view["props"]["text"]

arvadio.serve(preview, generative_ui="components", components=catalog)
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send **queue**. Look for **3 waiting** in the response. The example deliberately returns the preview text to test the contract without a model. Replace 3 in the preview call with -1. Validation should reject it before rendering.

## How it works

Pass `components=catalog` when serving an agent with components enabled. The registered renderer runs in Python and composes supported client primitives. A model supplies data, not a Python handler. Register only trusted code.

## If it fails

Check the unique name, field types and output tree. A successful preview does not mean every model can populate the input contract.

## Next steps

[Primitive catalog](/components/) · [Extension boundaries](/customization/extensions/)
