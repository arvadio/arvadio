---
title: "Middleware"
description: "Normalize a request before a LangChain agent calls its model."
---
Normalize a request before a LangChain agent calls its model.

## Run the example

Install `uv add "langchain>=1.7,<2"` and submit a message. The offline model replies **Request received.**

```python title="app.py"
import arvadio
from langchain.agents import create_agent
from langchain.agents.middleware import before_model
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.messages import HumanMessage

@before_model
def trim(state, runtime):
    last = state["messages"][-1]
    if isinstance(last, HumanMessage) and isinstance(last.content, str):
        return {"messages": [HumanMessage(
            id=last.id, content=last.content.strip()
        )]}
    return None

model = FakeListChatModel(responses=["Request received."])
agent = create_agent(model, tools=[], middleware=[trim])
arvadio.serve(agent)
```

## Preserve message identity

The messages reducer replaces a message when the update uses its existing ID. Creating a new ID here would append a second user turn. The isinstance checks leave tool results and non-text content intact.

Use middleware for model or tool policies inside create_agent. Use input_mapper for translating a prompt into a custom input outside the agent. Test guardrails against your provider and application data before deployment.

## Next steps

[Runtime context](/langgraph/context/) · [LangChain middleware](https://docs.langchain.com/oss/python/langchain/middleware/overview)
