---
hide:
  - toc
---

<div class="eyebrow">CLARIS &nbsp; / &nbsp; PYTHON &nbsp; · &nbsp; 0.4</div>

# A chat interface for your agent

Connect a compiled LangGraph workflow or a LangChain runnable. Claris renders the conversation, streams replies and brings a user back into the loop when your graph asks a question.

[Start building →](quickstart.md){ .md-button .md-button--primary }
[API reference](api.md){ .md-button }

If your application already exports a compiled graph named `app` from `main.py`, add one file beside it.

```python title="ui.py"
import claris
from main import app

claris.serve(agent=app, title="My Chatbot")
```

Run `claris run ui.py`. Your agent keeps its model, tools and checkpointer. The server opens a browser when it is ready.

![Claris chat workspace](assets/welcome.png)

## Build for your use case

<div class="routes" markdown>

[**Connect an existing database**<br>Reuse your saver and find earlier personal chats without copying messages. ↗](sqlite.md)

[**Build a Groq chatbot**<br>Stream a model response with LangGraph and SQLite, from an empty project. ↗](groq.md)

[**Request human approval**<br>Pause before a tool changes a record and resume on the same thread. ↗](human.md)

[**Deploy a shared app**<br>Separate owners, protect tool access and size worker capacity. ↗](deployment.md)

</div>

## How the pieces fit

| Layer | Responsibility |
|---|---|
| Your application | Model, prompts, tool permissions and business logic |
| LangGraph | State transitions, durable checkpoints and interrupts |
| Claris | Chat UI, owners, thread selection, background jobs and activity |
| Streamlit | Browser connection, rendering and interaction events |

For a single text transformation you can [serve a runnable](langchain.md) directly. Choose a graph with a persistent checkpointer when you need [recovery](recovery.md) after a restart.
