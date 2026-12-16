---
title: "Models and messages"
description: Connect a LangChain chat model to Arvadio and generate support email drafts from operator notes.
---
A support operator needs a second draft of an email. The model receives the operator’s notes and a fixed instruction to preserve facts and avoid commitments.

[Configure your provider](/providers/) first. Set `CHAT_MODEL` in the environment where you launch the server.

## 1. Build with LangChain

Save this as `main.py`.

```python title="main.py"
from os import environ
from langchain.chat_models import init_chat_model

model = init_chat_model(environ["CHAT_MODEL"])

from langchain_core.messages import HumanMessage, SystemMessage

def draft(notes):
    return [
        SystemMessage(content="Draft a short support reply. Never invent a date or promise a refund."),
        HumanMessage(content=notes),
    ]
```

Test the model directly in a Python shell. This call can incur provider charges.

```python
from main import model, draft
print(model.invoke(draft("Replacement approved. Shipment date unknown.")).text)
```

## 2. Turn a case into a prompt

Use `input_mapper=draft` so the person answering a case only has to paste the details. The mapper adds your drafting instructions. Save `app.py` beside `main.py`.

```python title="app.py"
import arvadio
from main import model, draft

arvadio.serve(
    model,
    input_mapper=draft,
    title="Support drafts",
    placeholder="Paste the case notes",
)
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

Send `Replacement approved. Shipment date unknown.` Check that the reply mentions the replacement and leaves the shipping date open.

## Before deployment

A direct model receives one prompt per turn. For follow-up questions that rely on earlier turns, [add graph memory](/langgraph/graphs/). Remove sensitive customer fields before passing notes to a hosted service. Arvadio renders text and output_text blocks, while reasoning blocks and tool calls stay out of chat text.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)

## Three examples to try

1. Ask for a two-line reply confirming a replacement. Check line count.
2. Include “arrival unknown” and check that the draft avoids promising a date.
3. Ask a follow-up that omits the original facts. A direct model needs history supplied explicitly to recall them.
