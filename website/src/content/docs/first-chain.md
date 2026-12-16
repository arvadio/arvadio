---
title: Your first LangChain app
description: Learn how a prompt, a model and an output parser work together.
---
Build a one-sentence translator. Start with a fixed answer so you can see exactly what goes into the model and what comes out. You only need [Arvadio installed](/installation/). No provider account is required.

## 1. Put three steps in a chain

Save this in an empty project folder.

```python title="main.py"
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.output_parsers import StrOutputParser

prompt = ChatPromptTemplate.from_template("Translate into French: {text}")
model = FakeListChatModel(responses=["Bonjour !"])
chain = prompt | model | StrOutputParser()

if __name__ == "__main__":
    print(chain.invoke("Hello!"))
```

Run `uv run python main.py`. You should see `Bonjour !`.

- The template fills its only blank with `Hello!`.
- The pipe operator `|` passes each result to the next step. The practice model always replies `Bonjour !`, even for a different input.
- The parser takes the reply text out of the model message. `invoke` runs the whole chain once.

## 2. Add a chat window

Create this second file beside `main.py`.

```python title="app.py"
import arvadio
from main import chain

arvadio.serve(chain, title="French tutor", suggestions=["Hello!"])
```

Run `uv run arvadio run app.py --no-share` (pip users can run `arvadio run app.py --no-share`). Click **Hello!** and compare the answer with the terminal. The test in `main.py` runs only when you launch that file directly.

## 3. Translate any sentence

[Choose a provider](/providers/) and configure `CHAT_MODEL`. For OpenAI install `python -m pip install langchain langchain-openai` or `uv add langchain langchain-openai`. Set `OPENAI_API_KEY` through your environment and `CHAT_MODEL=openai:gpt-4.1-mini`. Keep your existing app.py and replace main.py with this complete file.

```python
from os import environ
from langchain.chat_models import init_chat_model

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

model = init_chat_model(environ["CHAT_MODEL"])
prompt = ChatPromptTemplate.from_template("Translate into French: {text}")
chain = prompt | model | StrOutputParser()
```

Restart the app. Try `Where is the train station?`. You should now get a different translation. Next try [tools](/langchain/agents/) or the [LangChain quickstart](https://docs.langchain.com/oss/python/langchain/quickstart).

## Three examples to try

1. Send Hello! and expect Bonjour ! from the practice model.
2. Send Goodbye. The same output confirms the fake model is deterministic.
3. Change the fake response to Salut ! and restart. If Bonjour ! remains, verify the file and process you launched.
