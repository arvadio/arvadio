---
title: "Sidebar and layout"
description: "Make a single-purpose lookup screen without a conversation picker."
---
Make a single-purpose lookup screen without a conversation picker.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import arvadio

def lookup(order):
    status = {"A104": "Packed", "B225": "In transit"}
    return status.get(order.strip().upper(), "Order not found.")

arvadio.serve(lookup, threads=False, title="Order status")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Check the layout on a narrow phone and a desktop. Confirm there is no thread picker.

## How it works

The threads flag controls navigation. For development-only sizing use arvadio.Playground(sidebar_width=260, chat_width=720) as the playground option. Width values are in pixels.

## If it fails

If old conversations return after you enable the sidebar, check storage. Hiding a control never clears persisted records.

## Next steps

[Complete styling example](/customize/) · [Settings](/configuration/)
