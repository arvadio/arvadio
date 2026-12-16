---
title: "Agent middleware"
description: Apply LangChain middleware before a model call to remove customer identifiers from a support drafting workflow.
---
Keep a customer reference out of a draft sent to an external model. A before-model hook updates the user message using the original message ID.

[Configure your provider](/providers/) first. Set `CHAT_MODEL` in the environment where you launch the server.

## 1. Build with LangChain

Save this as `main.py`.

```python title="main.py"
from os import environ
from langchain.chat_models import init_chat_model

model = init_chat_model(environ["CHAT_MODEL"])

import re
from langchain.agents import create_agent
from langchain.agents.middleware import before_model
from langchain_core.messages import HumanMessage

@before_model
def hide_reference(state, runtime):
    last = state["messages"][-1]
    if isinstance(last, HumanMessage) and isinstance(last.content, str):
        text = re.sub(r"CUST-[0-9]+", "[customer]", last.content)
        return {"messages": [HumanMessage(id=last.id, content=text)]}
    return None

agent = create_agent(
    model,
    tools=[],
    middleware=[hide_reference],
    system_prompt="Summarize the support case in one sentence.",
)
```



## 2. Present the finished summary

Pass the agent with its middleware attached. With `stream=False` the browser waits for the completed response. Check the text sent to the model independently of the displayed answer. Save `app.py` beside `main.py`.

```python title="app.py"
import arvadio
from main import agent

arvadio.serve(agent, title="Case summaries", stream=False)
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

Enter `CUST-125 needs a new receipt.` Confirm the resulting transcript shows the placeholder and that the summary describes the receipt request.

## Before deployment

The expression covers only the sample reference format. Redact sensitive data before ingestion if original prompts must never appear in storage, traces, logs or browser state. Middleware operates after submission. Additional model calls, tools and attachments require their own controls.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)

## Three examples to try

1. Send “Update CUST-104”. Inspect the message after the hook for [customer].
2. Put CUST-104 and CUST-205 in one message. Both matches should change.
3. Try cust-104 with fictional data. The uppercase pattern misses it. Use a case-insensitive expression if both forms are valid.
