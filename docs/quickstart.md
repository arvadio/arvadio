# Connect your application

This guide assumes you have [installed Claris](installation.md). Start in your application directory. Keep your model initialization and graph compilation in an importable module. Streamlit reruns the UI script when users interact with the page.

## 1. Export your graph

If `main.py` already exports `app = graph.compile(...)`, keep it and continue to step 2. Put terminal input loops under a main guard so importing the module returns immediately.

For a self-contained first run, the following support router works without API keys. It records each request in memory and includes the turn number so you can check thread switching.

```python title="main.py"
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, END, MessagesState, StateGraph


def route(state: MessagesState):
    messages = state["messages"]
    text = messages[-1].text.lower()
    queue = "Billing" if "invoice" in text else "Support"
    turn = len(messages) // 2 + 1
    return {"messages": [("assistant", f"Request {turn} goes to {queue}.")]}


graph = StateGraph(MessagesState)
graph.add_node("route", route)
graph.add_edge(START, "route")
graph.add_edge("route", END)
app = graph.compile(checkpointer=InMemorySaver())
```

## 2. Add the interface

```python title="ui.py"
import claris
from main import app

claris.serve(
    agent=app,
    title="Support desk",
    description="What can we help you with?",
    suggestions=["Find my invoice", "Report a problem"],
)
```

Suggestion buttons submit their text as a real message. Omit them for an empty composer.

## 3. Start the server

```bash
claris run ui.py
```

Select **Find my invoice**. The offline router replies “Request 1 goes to Billing.” Send another message and confirm the number advances. Select **New chat** and send a new request. The number starts at one. Choose the earlier conversation in **Recent** to continue it.

The current conversation’s menu lets you pin, rename and delete the chat. Search filters by title. Deleting removes the sidebar entry and leaves the graph’s checkpoints intact.

## 4. Keep conversations after restart

InMemorySaver stores graph history in the Python process. Replace it in your backend with a durable saver for persistent conversations. Read [connect a database](sqlite.md) to recover earlier personal chats, or follow the [Groq integration](groq.md) for a complete model-backed workflow.
