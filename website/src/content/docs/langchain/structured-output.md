---
title: "Structured output"
description: Turn a help request into structured Pydantic data and format the result as a readable support triage card.
---
Convert a free-form help request into a triage card. A Pydantic schema constrains the route and urgency, and the display function selects the public fields.

[Configure your provider](/providers/) first. Set `CHAT_MODEL` in the environment where you launch the server.

## 1. Build with LangChain

Save this as `main.py`.

```python title="main.py"
from os import environ
from langchain.chat_models import init_chat_model

model = init_chat_model(environ["CHAT_MODEL"])

from typing import Literal
from pydantic import BaseModel, Field

class Ticket(BaseModel):
    queue: Literal["Billing", "Delivery", "Support"]
    priority: int = Field(ge=1, le=3, description="1 is urgent, 3 is routine")
    summary: str

triage = model.with_structured_output(Ticket)

def present(ticket: Ticket) -> str:
    return f"**{ticket.queue}** · P{ticket.priority}\n\n{ticket.summary}"
```



## 2. Format a ticket for the support queue

Pass the validated result to `present`. To change the layout without changing the classification schema, edit that function. Save `app.py` beside `main.py`.

```python title="app.py"
import arvadio
from main import triage, present

arvadio.serve(triage, output_mapper=present, title="Ticket triage")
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

Send `The same invoice was charged twice yesterday.` Expect a Billing card with one priority and a summary. Arvadio waits for the completed object before calling present.

## Before deployment

Choose a model with schema or tool support. Validate the result before routing a real ticket. A create_agent response_format lives in graph state under `structured_response`. For graphs, expose selected public fields with [history_mapper](/langgraph/state/).

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)

## Three examples to try

1. Report a duplicate charge. Compare the assigned queue with Billing.
2. Send a one-sentence issue and compare the displayed priority with the validated object.
3. Test the presenter with a long summary. Check wrapping on a phone before enabling automatic routing.
