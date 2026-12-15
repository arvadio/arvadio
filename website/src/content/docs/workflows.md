---
title: "Interrupts and human approval"
description: "Pause a graph for a decision, collect structured input and resume the same checkpoint."
---
Pause a graph for a decision, collect structured input and resume the same checkpoint.

## Run the example

Submit a draft. Choose **Approve**, submit the decision, then enter `{"edition": 2}`. Choose **Reject** in a second chat to test the shorter route.

```python title="app.py"
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.types import interrupt

import arvadio


def build():
    def review(state):
        choice = interrupt(
            {
                "question": "Publish this draft?",
                "details": state["messages"][-1].text,
                "choices": ["Approve", "Reject"],
            }
        )
        if choice == "Reject":
            return {"messages": [("assistant", "Rejected")]}
        details = interrupt(
            {
                "question": "Provide the edition as JSON",
                "format": "json",
                "example": {"edition": 2},
            }
        )
        return {"messages": [("assistant", f"{choice} · {details}")]}

    return (
        StateGraph(MessagesState)
        .add_node("review", review)
        .add_edge(START, "review")
        .compile(checkpointer=InMemorySaver())
    )


if __name__ == "__main__":
    arvadio.serve(agent=build(), description="Enter a draft for review.")
```

## Resume safely

When the graph pauses, Arvadio reads the saved interrupt ID, displays the choices and submits a Command with the response. A node can run again from the beginning during resume. Keep irreversible operations after approval and make them idempotent. The example only returns a decision and never publishes anything.

For free text, send a string or a dictionary with a question field. Include a choices array for a selection or format set to json for a JSON answer. The client renders these common shapes. Specialized middleware payloads may need an adapter.

## Next steps

[LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) · [Persistence](/memory/savers/)
