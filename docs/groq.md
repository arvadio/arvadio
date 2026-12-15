# Build a Groq chatbot with SQLite

This guide connects a real model to a persistent, single-user application. If your Groq backend already exports a compiled graph and connection, skip to **Add the UI**.

## Prepare the model

[Install Claris with SQLite](installation.md) and install the provider integration.

```bash
python -m pip install langchain-groq python-dotenv
```

Set `GROQ_API_KEY` in your environment or an untracked .env file. Model requests may incur charges. Use a model ID available to your Groq account.

## Define the backend

```python title="main.py"
import sqlite3
from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, END, MessagesState, StateGraph

load_dotenv()
llm = ChatGroq(model="openai/gpt-oss-20b")
conn = sqlite3.connect(
    Path(__file__).with_name("chatbot.db"), check_same_thread=False
)
checkpoint = SqliteSaver(conn)


def chat_node(state: MessagesState):
    reply = llm.invoke(state["messages"])
    return {"messages": [reply]}


graph = StateGraph(MessagesState)
graph.add_node("chat", chat_node)
graph.add_edge(START, "chat")
graph.add_edge("chat", END)
app = graph.compile(checkpointer=checkpoint)
```

MessagesState appends messages using the LangGraph message reducer. Return only the new reply. The database path is relative to the module, so changing the launch directory cannot accidentally create a second chatbot.db.

## Add the UI

```python title="ui.py"
import claris
from main import app, conn

claris.serve(
    agent=app,
    db=conn,
    title="My Chatbot",
    description="How can I help you today?",
    stream_nodes=["chat"],
)
```

## Check persistence

Run `claris run ui.py`. Ask the model to remember a short project name. Close the server, start it again and open the same conversation in the same browser. Ask for the project name. The existing thread supplies the model with the earlier messages.

The `db` option here is for a private machine. Remove it for a shared deployment. The compiled graph will still write to its attached saver. Review [ownership and deployment](deployment.md) before allowing other people to use the app.
