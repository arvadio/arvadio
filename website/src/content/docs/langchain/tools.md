---
title: "Tools and progress"
description: "Invoke a typed tool inside a graph and show a concise progress message."
---
Invoke a typed tool inside a graph and show a concise progress message.

## Run the example

Send `Three short words`. The editor calls count_words and returns **3**. Expand Activity to find the tool and the progress event.

```python title="app.py"
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.config import get_stream_writer
from langgraph.graph import START, MessagesState, StateGraph

import arvadio


@tool
def count_words(text: str) -> int:
    """Count words in a draft."""
    return len(text.split())


def build():
    def editor(state):
        get_stream_writer()({"type": "status", "message": "Checking draft length"})
        count = count_words.invoke({"text": state["messages"][-1].text})
        return {"messages": [("assistant", f"Word count is **{count}**.")]}

    return (
        StateGraph(MessagesState)
        .add_node("editor", editor)
        .add_edge(START, "editor")
        .compile(checkpointer=InMemorySaver())
    )


if __name__ == "__main__":
    arvadio.serve(agent=build(), agent_names={"editor": "Editor"})
```

## What is visible?

A tool description explains its purpose to a model. Tool arguments and results may contain sensitive content, so detail capture is disabled by default. Use a server-side redaction function if you need a summary.

```python
arvadio.serve(build(), show_tool_details=True, redact=lambda _: "[omitted]")
```

The get_stream_writer event in this example appears in the activity record. It does not become a chat message. For an external tool integration, adapt it to a LangChain tool and handle its connection lifetime in your backend.

## Next steps

[LangChain tools](https://docs.langchain.com/oss/python/langchain/tools) · [Human review](/workflows/)
