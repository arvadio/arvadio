---
title: "Streaming and reconnection"
description: "See model tokens as they arrive and reload the saved transcript after the run finishes."
---
See model tokens as they arrive and reload the saved transcript after the run finishes.

## Run the example

Send a long sentence and refresh the tab while the model is replying. The words should appear once in the final message.

```python title="app.py"
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph

import arvadio


def build():
    def reply(state):
        model = FakeListChatModel(
            responses=[
                f"Turn {len(state['messages']) // 2 + 1} · You said {state['messages'][-1].text}"
            ],
            sleep=0.035,
        )
        return {"messages": [model.invoke(state["messages"])]}

    return (
        StateGraph(MessagesState)
        .add_node("reply", reply)
        .add_edge(START, "reply")
        .compile(checkpointer=InMemorySaver())
    )


if __name__ == "__main__":
    arvadio.serve(
        agent=build(),
        description="What’s on your mind?",
        suggestions=[
            "Brainstorm ideas",
            "Write a draft",
            "Explain code",
            "Plan a trip",
        ],
    )
```

## Follow the response

1. The browser submits a turn to /api/run.
2. The server streams text changes over /api/events. A reconnect can replay the current partial text.
3. When the run ends, the client loads the final transcript from /api/chat.

For a graph with several models, set stream_nodes to the names of nodes whose output may be shown. A nostream tag suppresses token events from a model. Use stream=False to wait for the final state. A provider that returns a single message cannot supply intermediate tokens.

The square button requests cooperative cancellation. A blocking tool may finish before it can stop. A reported output limit can offer a follow-up on saved graphs. That is a separate model call.

## Next steps

[LangGraph streaming](https://docs.langchain.com/oss/python/langgraph/streaming) · [Troubleshooting](/troubleshooting/)
