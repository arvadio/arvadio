---
title: "Chat models and messages"
description: "Use a chat model directly when one prompt should produce one reply."
---
Use a chat model directly when one prompt should produce one reply.

## Run the example

Send `Hello`. This offline model emits a fixed reply in pieces so you can test streaming without API credentials.

```python title="app.py"
from langchain_core.language_models.fake_chat_models import FakeListChatModel
import arvadio

model = FakeListChatModel(responses=["Hello from the model."], sleep=0.03)
arvadio.serve(model, title="Model playground")
```

## Switch to Groq

Install `uv add langchain-groq python-dotenv` and set GROQ_API_KEY in your server environment. Replace the offline model with this block. Confirm that the model is available to your account.

```python
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()
model = ChatGroq(model="openai/gpt-oss-20b")
```

Direct models receive one prompt at a time. Use a [checkpointed graph](/langgraph/graphs/) to supply prior messages. Arvadio reads text and output_text blocks from AI messages. Tool calls, private reasoning and binary content are excluded from the transcript.

## Next steps

[LangChain messages](https://docs.langchain.com/oss/python/langchain/messages) · [Streaming](/streaming/)
