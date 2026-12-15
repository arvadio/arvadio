---
title: "Prompts, chains and parsers"
description: "Connect a multi-variable prompt to a model and a string output parser."
---
Connect a multi-variable prompt to a model and a string output parser.

## Run the example

Ask `What is a checkpoint?`. The offline model returns a fixed sentence. Replace it with your provider to get generated answers.

```python title="app.py"
import arvadio
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

prompt = ChatPromptTemplate.from_messages([
    ("system", "Explain this to a {reader}."),
    ("human", "{question}"),
])
model = FakeListChatModel(responses=["A checkpoint saves progress."])
chain = prompt | model | StrOutputParser()

arvadio.serve(
    chain,
    input_mapper=lambda text: {"reader": "beginner", "question": text},
)
```

## Check the input contract

Arvadio calls input_mapper once on the original user text before invoking the chain. The sidebar preserves the original prompt. Each prompt variable needs a matching dictionary key. You can test prompt formatting without a provider.

```python
value = prompt.invoke({"reader": "beginner", "question": "What is state?"})
assert value.messages[-1].content == "What is state?"
```

The pipe operator composes a runnable sequence. StrOutputParser turns model chunks into text. When a parser emits partial dictionaries, use output_mapper to format the completed object once.

## Next steps

[Structured outputs](/langchain/structured-output/) · [LangChain models](https://docs.langchain.com/oss/python/langchain/models)
