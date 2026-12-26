---
title: "Custom CSS and localization"
description: "Localize the welcome copy and scope a visual change to the welcome heading."
---
Localize the welcome copy and scope a visual change to the welcome heading.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import arvadio

def lookup(order):
    status = {"A104": "Packed", "B225": "In transit"}
    return status.get(order.strip().upper(), "Order not found.")

arvadio.serve(lookup, title="Pedidos", placeholder="Número de pedido", custom_css=".welcome h1 { letter-spacing: normal; }")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Verify the Spanish placeholder, then send A104. The English lookup value comes from the Python function.

## How it works

Custom CSS affects the browser and must be developer-owned. Translate the function output in your application. Changing labels does not translate framework errors or model replies.

## If it fails

Inspect the current DOM after upgrading. Prefer first-class settings to selectors and never interpolate user input into styles.

## Next steps

[Complete styling example](/customize/) · [Settings](/configuration/)
