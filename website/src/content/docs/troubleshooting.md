---
title: Troubleshooting
description: Diagnose Arvadio startup issues, missing conversations and interrupted replies with practical troubleshooting steps.
---
If the reply shows a code such as MODEL02 or DATA01, start with the [error reference](/errors/).

## Isolate a connection problem

Run this local generator on the same port as your app after stopping the old process. If both lines arrive, check the model and graph before changing your browser settings.

```python title="app.py"
import time
import arvadio

def probe(prompt):
    yield "First line.\n\n"
    time.sleep(0.4)
    yield "Last line."

arvadio.serve(probe, title="Streaming check")
```

## The response stops halfway

Reload the conversation. The server continues running after a dropped connection. The browser reconnects and fetches the final saved transcript. If the provider reports a token limit, increase the output budget in your model configuration or use **Continue response** on a saved graph. This sends another model request and may incur charges. The square stop control requests cooperative cancellation. A blocking tool can take time to return.

## The sidebar is empty

Check the absolute database path and the graph's active saver. With SQLite you can print `conn.execute("PRAGMA database_list").fetchall()` locally to verify the file. Select personal history only for a dedicated private database. Use the refresh control next to Conversations. If the graph uses a custom state shape, supply a history mapper.

## The database is locked

Close other database editors and finish open transactions. Use the same connection as the graph and enable cross-thread access for SQLite. Keep a backup before making schema changes.

## A service rejected the request

Check provider credentials on the server, model availability and request quota. Keep keys out of browser messages and bug reports. Enable debug only in a private development environment.

## Three examples to try

1. No terminal command found. Run uv run arvadio --version inside the project to check its environment.
2. The page opens but a request fails. Inspect Activity for the affected run.
3. A local reply streams but the proxy buffers it. Compare both paths with the same long prompt.
