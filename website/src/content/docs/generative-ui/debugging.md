---
title: "Debug a missing display"
description: "Reproduce a rejected display without rerunning a production workflow."
---
Reproduce a rejected display without rerunning a production workflow.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import arvadio

def lookup(order):
    status = {"A104": "Packed", "B225": "In transit"}
    return status.get(order.strip().upper(), "Order not found.")

arvadio.serve(lookup, debug=True, generative_ui="components")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send **A104**. Expect **Packed**. This function cannot emit a model tool call. Enabling components alone cannot turn a string into a widget. On the development branch open the Inspector and use the display validator to try a valid chart and then a missing axis.

## How it works

Check four boundaries in order. Was the tool offered? Did the model call it? Did the server accept the arguments? Did the browser render the returned tree? UI01 can accompany a completed text turn. A provider rejecting the request before generation may leave no usable text.

## If it fails

Check the configured mode, supported client, provider response and field path. For a schema-valid view with wrong values, [verify display data](/interactive/#verify-display-data-against-a-trusted-source). Never repeat a graph with side effects just to obtain a chart.

## Next steps

[Error codes](/errors/) · [Developer Inspector](/debugging/)
