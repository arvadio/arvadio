---
title: "Custom display tools"
description: "Inspect the display functions before combining them with business tools."
---
Inspect the display functions before combining them with business tools.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import arvadio

catalog = {mode: arvadio.get_tools(mode) for mode in ("off", "components", "full")}

def inspect_tools(mode):
    if mode not in ("off", "components", "full"):
        return "Choose off, components or full."
    names = [t["function"]["name"] for t in catalog[mode]]
    return ", ".join(names) or "No display tools"

arvadio.serve(inspect_tools, suggestions=["off", "components", "full"])
```

```bash
arvadio run app.py --no-share
```

## Check the result

Choose **off**. Expect **No display tools**. Components includes `render_ui`. Full also includes the app tools. No model call is required.

## How it works

The example builds its catalog at startup. Inside a live run, `get_tools()` respects the active mode, permissions and client capabilities. Do not reuse a global catalog to bypass those filters.

For explicit binding use `bound = llm.bind_tools([lookup_order, *arvadio.get_tools("components")])`, where lookup_order is a LangChain tool. Keep the definitions aligned with the server mode. These are display schemas. A business executor must handle only business calls.

## If it fails

Avoid name collisions. Do not force a tool choice on ordinary turns. If a provider rejects a schema inspect its support for nested objects and optional parameters. Prefer the graph wrapper when you want the server to choose available tools.

## Next steps

[Graph wrapper](/generative-ui/langgraph/) · [Custom components](/generative-ui/custom-components/)
