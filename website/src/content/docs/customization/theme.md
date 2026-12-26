---
title: "Theme and design tokens"
description: "Match the interface to the operating system and set an accent color."
---
Match the interface to the operating system and set an accent color.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import arvadio

def lookup(order):
    status = {"A104": "Packed", "B225": "In transit"}
    return status.get(order.strip().upper(), "Order not found.")

arvadio.serve(lookup, theme="system", accent="#7257dd", font="system")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Switch the operating system between light and dark. Check button contrast, keyboard focus and code samples.

## How it works

The client reads the theme and accent from application configuration. Choose dark or light for a fixed theme. Font choices apply to the shell.

## If it fails

Use a six-digit hex color and verify both themes before adding CSS.

## Next steps

[Complete styling example](/customize/) · [Settings](/configuration/)
