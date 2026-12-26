---
title: "Developer Inspector"
description: "Trace a timeout with a controlled example before debugging a real provider."
---
Trace a timeout with a controlled example before debugging a real provider.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import arvadio

def lookup(sku):
    if sku.strip() == "timeout":
        raise TimeoutError("Simulated inventory timeout")
    return "Inventory service reachable"

arvadio.serve(lookup, debug=True, host="127.0.0.1")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send **timeout**, then **T12**. Compare the failed turn with the successful one. Record the run ID and NET01 on the failure. The second request should return **Inventory service reachable**.

## How it works

Arvadio separates the short user-facing hint from local diagnostics. On the development branch open **Developer trace** to inspect the selected execution. The STREAM entry reports text timing at the server. Model usage can be unavailable for a Python function. A zero chunk count alone does not identify a provider fault.

## If it fails

Keep debug sessions on loopback. If the trace is unavailable check the installed version, debug flag and browser ownership. Production and shared environments may restrict access. Never put credentials into an error reproduction.

## Next steps

[Export a safe report](/debugging/reports/) · [Provider diagnostics](/diagnostics/) · [Errors by code](/errors/)
