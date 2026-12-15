---
title: "Functional API"
description: "Use an entrypoint and tasks when ordinary Python control flow fits the workflow."
---
Use an entrypoint and tasks when ordinary Python control flow fits the workflow.

## Run the example

Send `two   words`. The normalized answer contains a single space.

```python title="app.py"
import arvadio
from langgraph.func import entrypoint, task

@task
def normalize(text: str) -> str:
    return " ".join(text.split())

@entrypoint()
def clean(text: str) -> dict:
    return {"input": text, "answer": normalize(text).result()}

def history(state):
    return [("user", state["input"]), ("assistant", state["answer"])]

arvadio.serve(clean, input_mapper=str, history_mapper=history, stream=False)
```

## Plan for replay

This example uses one independent invocation per prompt. input_mapper passes a string directly to the entrypoint. history_mapper exposes its return value. To resume interruptions you need a checkpointer and a saved state shape that can reconstruct all earlier turns. Wrap external side effects in idempotent tasks and avoid nondeterministic decisions during replay.

## Next steps

[Functional API](https://docs.langchain.com/oss/python/langgraph/functional-api) · [Approvals](/workflows/)
