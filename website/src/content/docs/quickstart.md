---
title: Start a chat app
description: Run a working example with Python and uv.
---
Use Python 3.11–3.14. The Python package includes the built web client. Install the GitHub version while the first PyPI release is pending.

```bash
uv init my-chat
cd my-chat
uv add "arvadio @ git+https://github.com/arvadio/arvadio.git@main"
```

## Test the interface offline

Save this as `app.py`. A generator lets you see each piece of a reply without a model account.

```python title="app.py"
import time
import arvadio

def reply(prompt: str):
    for part in ["## Your message\n\n", prompt, "\n\n**Received.**"]:
        yield part
        time.sleep(0.3)

arvadio.serve(agent=reply, title="My Chatbot", suggestions=["Hello", "Test Markdown"])
```

```bash
uv run arvadio run app.py
```

Open the printed local address if your browser does not open automatically. Send a message, start another chat, then choose the first title in the sidebar. Stop the server with Ctrl+C.

## Switch to your own graph

Import a compiled graph from your own project in place of the example function. The graph should accept a messages list and return assistant messages. For a private graph with a saver, follow the [database guide](../chat-history/).
