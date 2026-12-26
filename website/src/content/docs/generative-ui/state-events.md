---
title: "State, events and submissions"
description: "Trace the difference between editing a form, submitting it and authorizing a business action."
---
Trace the difference between editing a form, submitting it and authorizing a business action.

## Try it locally

If you have a tool-capable model called `llm` in `main.py`, keep it. Otherwise install `arvadio`, `langchain` and your [provider package](/providers/). Configure its credentials and set `CHAT_MODEL` to the provider and model ID, for example `openai:gpt-4.1-mini`. Model requests can incur charges.

```python title="main.py"
import os
from langchain.chat_models import init_chat_model

llm = init_chat_model(os.environ["CHAT_MODEL"])
```

Save the launcher alongside it.

```python title="app.py"
from main import llm
import arvadio

arvadio.serve(llm, generative_ui="components", storage="drafts.sqlite")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Ask for **a form with one required city field and an optional date**. If a form appears, enter a sample city, wait for the draft to save and reload. Check that editing did not send a new message. Confirm once and count new turns.

## How it works

Input edits use UI state updates. A confirmed form uses a run request with an idempotency key. The values become a user message. Filtering a table is browser-local. None of those operations authorizes a purchase. Server-side checks must enforce identity, permitted fields and action ownership.

## If it fails

If a draft disappears, check the active chat and the PUT request to /api/ui. For duplicate submissions inspect operation keys before retrying. Never ask for credentials in generated fields.

## Next steps

[Protocol](/protocol/) · [Human approval](/workflows/)
