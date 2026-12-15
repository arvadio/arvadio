# Serve a LangChain runnable

A runnable receives the current prompt as a string. Claris consumes its async stream and renders incremental text. Use a runnable when each request is independent, such as classifying a support ticket or summarizing pasted text.

## Adapt an existing chain

Suppose your chain accepts a dictionary with a question key and returns an answer. Wrap it once at the boundary. This runnable demonstrates the same input and output contract without a provider.

```python
import claris
from langchain_core.runnables import RunnableLambda

def route(inputs):
    text = inputs["question"].lower()
    return {"answer": "Billing" if "invoice" in text else "Support"}

chain = RunnableLambda(lambda text: {"question": text}) | RunnableLambda(route)
claris.serve(agent=chain, title="Route a request")
```

Replace the second runnable with your chain. Supported outputs include text, AIMessage and dictionaries with answer, output, response, content, result or messages. Return incremental chunks when streaming. Repeated snapshots of the full answer will appear duplicated.

## Choose where memory lives

The display transcript lives in memory unless you set storage. That transcript is separate from the next request’s input. If the model must remember earlier turns, pass a [compiled graph](langgraph.md) with a checkpointer or implement memory in the chain itself.

For a [LangChain agent](https://docs.langchain.com/oss/python/langchain/agents) built on LangGraph, pass the compiled agent directly so Claris can discover its checkpointer. Wrapping a compiled graph in RunnableLambda hides its state interface.

## Serve a plain function

```python
import claris
from langchain_core.callbacks.manager import dispatch_custom_event

def summarize(text: str) -> str:
    dispatch_custom_event("claris_status", "Counting words")
    return f"{len(text.split())} words across {len(text.splitlines())} lines."

claris.serve(agent=summarize, title="Draft statistics", allow_regenerate=True)
```

Regeneration calls the function again with the last prompt. Enable it only when repeating the request is safe.
