---
title: "Connect an existing agent"
description: "Keep your agent code in its current module and launch Arvadio from a separate entry point."
---
Keep your agent code in its current module and launch Arvadio from a separate entry point.

## Try it locally

Install Arvadio in the same environment as your project. Export your existing callable, runnable or compiled graph as `app`. For a working offline example, copy the [counting graph](/quickstart/langgraph/) into `main.py` without its last serve call. Keep this file beside `main.py`.

For a minimal two-file check, use this temporary agent in a fresh directory. Skip this file when your project already exports `app`.

```python title="main.py"
def app(question):
    return "Billing" if "invoice" in question.lower() else "Support"
```

Save this launcher next to your agent.

```python title="app.py"
from main import app
import arvadio

arvadio.serve(agent=app, stream=True, threads=True)
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send a question your terminal agent already handles. Compare one turn with a fresh terminal session. Reopen the same chat for a follow-up.

## How it works

Importing main executes its top-level statements. Keep graph construction there and move terminal input loops under `if __name__ == "__main__":`. Arvadio accepts the existing compiled object. It does not need another model to show a text answer. Graph memory still depends on the graph’s own checkpointer.

## If it fails

If startup waits at a terminal prompt, check for an unguarded input loop. If the agent expects a dictionary other than messages, map the input explicitly with [input_mapper](/api-internals/).

## Next steps

[Existing database](/chat-history/) · [Compare responses](/debugging/streaming-history/)
