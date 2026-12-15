![Arvadio — The freedom to build.](https://raw.githubusercontent.com/arvadio/arvadio/main/website/public/banner.svg)

# Arvadio

Give a LangGraph graph, LangChain runnable or Python function a streaming chat interface. A FastAPI server runs your agent and serves the compiled React client. End users only need Python.

[Documentation](https://arvadio.github.io/arvadio/) · [Database guide](https://arvadio.github.io/arvadio/chat-history/) · [API](https://arvadio.github.io/arvadio/reference/)

## Install

Use Python 3.11–3.14. Install the GitHub version before the first PyPI release.

```bash
uv add "arvadio[sqlite] @ git+https://github.com/arvadio/arvadio.git@main"
```

## Continue an existing chatbot

If your existing `main.py` exports a compiled graph with a checkpointer, create `app.py` alongside it.

```python
import arvadio
from main import app

arvadio.serve(
    agent=app,
    title="My Chatbot",
    description="How can I help you today?",
    history="local",
)
```

```bash
uv run arvadio run app.py
```

Run from the original database directory. Personal mode lists your existing threads and continues each conversation under its original ID. You can pass `db=conn` instead of `history="local"` to check that the graph uses the connection you expect.

**Only use personal mode with a private, single-user database.** Every browser accessing this local server can read its conversations. Never forward it through a tunnel. Omit both options for browser-specific sidebars. Add authentication and authorization before exposing an app publicly.

## Try it without a model key

```python
import arvadio

def reply(prompt: str):
    yield "## Your message\n\n"
    yield prompt

arvadio.serve(agent=reply, title="Echo", suggestions=["Try a reply"])
```

![A running Arvadio workspace](https://raw.githubusercontent.com/arvadio/arvadio/main/website/public/workspace.png)

## What ships

- A dark, responsive React interface with assistant-ui, Tailwind and shadcn/ui. Search titles, pin conversations, attach text files and copy Markdown.
- Server-sent events, reconnection to running tasks, cooperative cancellation and a final read from saved graph state.
- LangGraph interrupts, including approvals and JSON responses. Replay is opt-in.
- Temporary memory, SQLite and compatible synchronous or asynchronous LangGraph savers. Custom catalogs can supply thread IDs.
- A ready-to-install Python wheel with the Vite build inside it.

See [contributing](CONTRIBUTING.md) to build the frontend, run tests and prepare a PyPI release.
