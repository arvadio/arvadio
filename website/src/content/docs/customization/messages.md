---
title: "Composer and messages"
description: "Give people a useful example before they send a message and bound input size."
---
Give people a useful example before they send a message and bound input size.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import arvadio

def lookup(order):
    status = {"A104": "Packed", "B225": "In transit"}
    return status.get(order.strip().upper(), "Order not found.")

arvadio.serve(lookup, placeholder="Enter an order ID, e.g. A104", max_chars=40, suggestions=["B225"])
```

```bash
arvadio run app.py --no-share
```

## Check the result

Try a blank message, A104 and a longer sentence. Confirm the input limit and the unknown-order fallback.

## How it works

The placeholder disappears when typing starts. The server checks max_chars. The model output budget is a separate provider setting.

## If it fails

For truncated answers inspect the finish reason. Changing the composer limit cannot increase generated output.

## Next steps

[Complete styling example](/customize/) · [Settings](/configuration/)
