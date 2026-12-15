---
hide:
  - toc
---

<div class="eyebrow">CLARIS &nbsp; / &nbsp; DEVELOPER GUIDES &nbsp; · &nbsp; 0.3</div>

# Give your graph a chat interface.

Connect an existing LangGraph or LangChain workflow. Keep your tools, model and database. Claris handles the conversation, streaming and human approvals.

[Get started →](quickstart.md){ .md-button .md-button--primary }
[Install Claris](installation.md){ .md-button }

```python title="ui.py"
from examples.minimal import build
import claris

claris.serve(agent=build(), title="My Chatbot")
```

Run `claris run ui.py` from the checkout. The example works offline. Replace `build()` with your compiled graph when you are ready.

## Choose a workflow

<div class="routes" markdown>

[**01 &nbsp; Restore SQLite chats**<br>Bring existing threads into your sidebar and continue where you left off. ↗](sqlite.md)

[**02 &nbsp; Connect a graph**<br>Map custom state, select streaming nodes and reuse your saver. ↗](langgraph.md)

[**03 &nbsp; Ask for approval**<br>Collect structured feedback before a graph takes action. ↗](human.md)

[**04 &nbsp; Recover a run**<br>Inspect pending work and resume from a durable checkpoint. ↗](recovery.md)

</div>

Streamlit renders the chat. LangChain supplies callbacks and LangGraph manages checkpoints. See [deployment](deployment.md) for identity, privacy and scaling considerations.
