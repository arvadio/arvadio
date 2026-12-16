---
title: "Prompts, chains and parsers"
description: Build a LangChain prompt pipeline that rewrites release notes for customers and connect it to Arvadio.
---
Turn release notes written for engineers into a customer announcement. A prompt template supplies the audience and a parser converts model output to text.

[Configure your provider](/providers/) first. Set `CHAT_MODEL` in the environment where you launch the server.

## 1. Build with LangChain

Save this as `main.py`.

```python title="main.py"
from os import environ
from langchain.chat_models import init_chat_model

model = init_chat_model(environ["CHAT_MODEL"])

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

prompt = ChatPromptTemplate.from_messages([
    ("system", "Write release notes for {audience}. Use short bullets. Preserve version numbers."),
    ("human", "{changes}"),
])
release_notes = prompt | model | StrOutputParser()
```

Check that the prompt works before connecting a model.

```python
from main import prompt
value = prompt.invoke({"audience": "store owners", "changes": "CSV exports"})
assert value.messages[-1].content == "CSV exports"
```

## 2. Supply the audience in Python

The chain expects two template variables. Set `audience` once and pass each incoming message as `changes`. Save `app.py` beside `main.py`.

```python title="app.py"
import arvadio
from main import release_notes

arvadio.serve(
    release_notes,
    input_mapper=lambda text: {"audience": "store owners", "changes": text},
    title="Release notes",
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

Send `v2.8 adds weekly CSV exports. Existing exports still work.` Check that the reply retains the version and explains the change in plain language.

## Before deployment

Validate template keys before deployment. The input mapper runs once for each prompt. For parsers that emit progressively larger dictionaries, [format the completed result](/langchain/structured-output/) to avoid duplicated output.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)

## Three examples to try

1. Send “v2.8 adds CSV downloads.” Verify the version survives the rewrite.
2. Send “Export limit changed from 50 to 75.” Check both numbers and their direction.
3. Remove the launch date from a draft. Reject any generated announcement that invents one.
