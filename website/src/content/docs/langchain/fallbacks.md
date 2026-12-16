---
title: "Retries and fallbacks"
description: Add a fallback model to a LangChain support workflow and test what happens when the primary model times out.
---
Keep a support drafting service available when its primary backend times out. Test the failure path first with a deterministic timeout.

This example runs locally without a model account.

## 1. Build with LangChain

Save this as `main.py`.

```python title="main.py"
from langchain_core.runnables import RunnableLambda

def primary(prompt):
    if "simulate" in prompt.lower():
        raise TimeoutError("Maintenance window")
    return f"Draft request received: {prompt}"

def fallback(prompt):
    return "Drafting is unavailable. Save the case for manual review."

chain = RunnableLambda(primary).with_fallbacks(
    [RunnableLambda(fallback)], exceptions_to_handle=(TimeoutError,)
)
```



## 2. Wait for the successful response

Set `stream=False` to wait for a complete answer before displaying it. This keeps partial output from the failed attempt out of the chat. Save `app.py` beside `main.py`.

```python title="app.py"
import arvadio
from main import chain

arvadio.serve(chain, title="Service desk", stream=False)
```

## 3. Check the result

**pip environment**

```bash
arvadio run app.py --no-share
```

**uv environment**

```bash
uv run arvadio run app.py --no-share
```

Send `simulate` to exercise the fallback. Send a short case description to test the primary service.

## Before deployment

Replace the two functions with compatible model runnables. Limit retries to transient errors. Do not retry writes blindly. A fallback after partial tokens have already been emitted can create a misleading combined answer. Prefer final-result formatting when switching providers.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)

## Three examples to try

1. Send a short issue description to exercise the primary path.
2. Enter simulate to force the backup path and compare its answer.
3. Send the original issue again. A single failed turn should not permanently switch the primary service.
