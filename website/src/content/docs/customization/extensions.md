---
title: "Custom panels and renderers"
description: "Choose a supported extension point before forking the frontend."
---
Choose a supported extension point before forking the frontend.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import arvadio

def lookup(order):
    status = {"A104": "Packed", "B225": "In transit"}
    return status.get(order.strip().upper(), "Order not found.")

arvadio.serve(lookup, title="Orders", description="Try A104", font="mono")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send A104 and verify the ordinary text response. Decide whether the next requirement concerns data, a message view or the whole shell.

## How it works

For message-specific layouts use the [component catalog](/components/). For a separate customer dashboard use the [client protocol](/clients/). The 0.11.1 component registry composes supported views. It does not install arbitrary React packages into the bundled browser.

## If it fails

Avoid importing internal client modules as a stable SDK. Keep business actions in an authenticated service.

## Next steps

[Complete styling example](/customize/) · [Settings](/configuration/)
