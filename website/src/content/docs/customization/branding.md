---
title: "Branding and welcome screen"
description: "Distinguish your support desk from the agent that answers questions."
---
Distinguish your support desk from the agent that answers questions.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import arvadio

def lookup(order):
    status = {"A104": "Packed", "B225": "In transit"}
    return status.get(order.strip().upper(), "Order not found.")

arvadio.serve(lookup, brand="Northwind", title="Order help", description="Enter your order number.", suggestions=["A104", "B225"])
```

```bash
arvadio run app.py --no-share
```

## Check the result

Start a new chat. Check the tab title and welcome text. Click A104 and expect Packed.

## How it works

Suggestions become user input when selected. Description and brand label the interface. They do not add system messages to the model.

## If it fails

Use at most four short suggestions. Avoid patient identifiers, customer names or private records on a shared welcome screen.

## Next steps

[Complete styling example](/customize/) · [Settings](/configuration/)
