---
title: "Structured output"
description: "Format the completed result of a JSON parser without appending a new copy for every partial object."
---
Format the completed result of a JSON parser without appending a new copy for every partial object.

## Run the example

Send `Check my invoice`. The result appears once as **Billing** · Priority 2.

```python title="app.py"
import arvadio
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.output_parsers import JsonOutputParser

model = FakeListChatModel(responses=['{"category":"Billing","priority":2}'])
chain = model | JsonOutputParser()

def present(result):
    return f"**{result['category']}** · Priority {result['priority']}"

arvadio.serve(chain, output_mapper=present)
```

## Choose a mapper

For a runnable, output_mapper receives the final object from invocation and must return a string. This waits for the complete result. For a Pydantic schema, read its attributes in the mapper. Avoid serializing private fields.

A LangChain agent is a compiled graph. If it writes structured_response, use history_mapper to build public rows from state. For example, this mapping handles a single-turn graph whose result uses the same dictionary schema as above.

```python
def public_history(state):
    messages = state.get("messages", [])
    users = [m.text for m in messages if m.type == "human"]
    if not users:
        return []
    rows = [("user", users[-1])]
    if state.get("structured_response"):
        rows.append(("assistant", present(state["structured_response"])))
    return rows
```

For multi-turn structured responses, append formatted answers to graph state so older results remain available.

## Next steps

[Custom graph state](/langgraph/state/) · [LangChain response formats](https://docs.langchain.com/oss/python/langchain/structured-output)
