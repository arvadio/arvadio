---
title: "Quickstart with ChatOpenAI"
description: "Connect a chat model directly and check a streamed answer before adding a graph."
---
Connect a chat model directly and check a streamed answer before adding a graph.

## Try it locally

This example can incur provider charges. For a free local walkthrough use the [offline quickstart](/quickstart/). Install `pip install arvadio langchain langchain-openai` or `uv add arvadio langchain langchain-openai`. Set `OPENAI_API_KEY` through your secret manager and `OPENAI_MODEL` to a chat model available to your account.

```python title="app.py"
import os
import arvadio
from langchain.chat_models import init_chat_model

model = init_chat_model("openai:" + os.environ["OPENAI_MODEL"])
arvadio.serve(model, stream=True, title="Release notes")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Ask **Rewrite “Fixed a crash on empty uploads” in plain English.** Expect a short explanation. Exact words and chunk sizes depend on the model.

## How it works

The openai prefix selects ChatOpenAI. LangChain reads credentials from the server environment. The browser sends a message to Arvadio. The chat model receives the conversation and produces message chunks. Arvadio sends available text to the browser and saves the completed turn. This example registers no tools.

## If it fails

For a missing variable, set it in the same shell that starts the server. For a 401 check credentials, for a 403 check model access and for a 429 check quota and retry timing. Never paste a key into chat or an issue.

## Next steps

[Other providers](/providers/) · [Stream timing](/streaming/)
