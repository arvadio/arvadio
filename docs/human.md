# Ask for human approval

Use a LangGraph interrupt before an action that needs human authorization. For example, a support assistant can draft a customer reply, ask a reviewer to approve the wording and route a rejection back to editing.

## Add a review node

This complete offline workflow records a decision without sending any external message. Save it as main.py and use the UI from the [quickstart](quickstart.md).

```python title="main.py"
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, END, MessagesState, StateGraph
from langgraph.types import interrupt

def review(state):
    decision = interrupt({
        "question": "Approve this draft?",
        "details": state["messages"][-1].text,
        "choices": ["Approve", "Reject"],
    })
    if decision == "Approve":
        return {"messages": [("assistant", "Approved for delivery.")]}
    reason = interrupt("What should change?")
    return {"messages": [("assistant", f"Revision requested — {reason}")]}

graph = StateGraph(MessagesState)
graph.add_node("review", review)
graph.add_edge(START, "review")
graph.add_edge("review", END)
app = graph.compile(checkpointer=InMemorySaver())
```

Start the app and submit a draft. Choose Reject and explain the change. The second question resumes on the original thread. The graph receives exactly the submitted value.

## Response formats

| Payload | Control |
|---|---|
| A string | Plain question and a text response |
| A dictionary with a choices list | A single selection preserving the scalar type |
| A dictionary with format set to json | JSON editor with parsing before submission |
| Other JSON | Readable payload with a text or JSON reply |
| A static breakpoint | Continue without submitting a value |

Claris associates answers with interrupt IDs. Parallel questions must all be answered before submission. Validate decisions and authorization in your graph before performing the requested action.

A resumed node starts again from its beginning. Keep interrupt order stable and place irreversible effects in a separate node behind the decision. Use durable checkpoints when a review might outlive the server. See [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts).
