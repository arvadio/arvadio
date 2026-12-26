---
title: "Playground configuration"
description: "Choose which settings belong in Python, which belong to the launcher and which change the workflow."
---
Choose which settings belong in Python, which belong to the launcher and which change the workflow.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import arvadio

def lookup(order):
    status = {"A104": "Packed", "B225": "In transit"}
    return status.get(order.strip().upper(), "Order not found.")

arvadio.serve(
    lookup, title="Fulfillment", suggestions=["A104", "B225"],
    stream=False, threads=True, max_chars=100,
)
```

```bash
arvadio run app.py --no-share
```

## Check the result

Choose **B225**. Expect **In transit**. Change the title and restart. The lookup code and returned value stay the same.

## How it works

The launcher imports your file and resolves server options. Arvadio validates the application configuration before creating routes. The client reads public values such as the title and suggestions. Server-side limits still apply when another client makes a request.

| Goal | Options | Guide |
|---|---|---|
| Choose visible text | `stream`, `stream_nodes` | [Streaming](/streaming/) |
| Reopen chats | `threads`, `history`, `db`, `storage` | [Persistence](/persistence/) |
| Adapt a graph | `input_mapper`, `output_mapper`, `file_mapper` | [Python options](/api-internals/) |
| Add views | `generative_ui`, `components`, `assets` | [Display tools](/interactive/) |

## If it fails

For an unexpected keyword error, run `python -c "import arvadio; print(arvadio.__version__, arvadio.__file__)"` in the launch environment. Compare the installed release with the reference below.

## Next steps

[All settings and defaults](/api-internals/) · [Release signature](/releases/0.11.0/signatures.md) · [CLI flags](/cli/)
