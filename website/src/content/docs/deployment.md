---
title: Run and deploy
description: Run Arvadio locally or mount its FastAPI app on an ASGI server. Configure sharing, storage and deployment safeguards.
---
**Local development only.** Before exposing any service read [single-host deployment](/production/), [coordination limits](/distributed/) and [operations](/operations/).

For a single local process, run `uv run python app.py` and visit http://127.0.0.1:8800. Send a message to check that your server and browser can communicate.

```python title="app.py"
import arvadio

def health_reply(prompt):
    return "The model endpoint is ready for testing."

arvadio.serve(health_reply, port=8800, open_browser=False, share=False)
```

The wheel bundles the React application. FastAPI serves static files, JSON endpoints and a server-sent event stream. Uvicorn starts with the Python process.

**pip environment**

```bash
arvadio run app.py --no-share --port 8501 --no-browser
```

**uv environment**

```bash
uv run arvadio run app.py --no-share --port 8501 --no-browser
```

Use `arvadio.toml` beside your script to save launch settings.

```toml
[server]
port = 8501
network = false
open_browser = true
```

## Existing ASGI infrastructure

```python title="server.py"
from main import app
import arvadio

api = arvadio.create_app(agent=app, title="Assistant")
```

**pip environment**

```bash
uvicorn server:api --host 127.0.0.1 --port 8501
```

**uv environment**

```bash
uv run uvicorn server:api --host 127.0.0.1 --port 8501
```

Use the origin root on 0.8. The 0.9 client also supports a mounted prefix with a trailing slash. Preserve the public host and scheme, disable buffering on `/api/events`, allow long reads and use `/health` for liveness and `/ready` for 0.9 readiness. Use one worker for in-process sessions and cancellation. An external saver persists checkpoints but does not distribute running jobs. Limit request bodies and concurrency at your ingress.

Use `--network` only on a trusted LAN. Place authentication, TLS, per-user authorization and rate controls in front of public deployments. Browser cookies separate sidebars but do not authenticate users. Never forward a personal history server. Keep model credentials in the backend.

## Three examples to try

1. Run the local service on port 8800 and submit one short request.
2. Connect through the reverse proxy and compare when the first text arrives. A delayed burst can indicate buffering.
3. Restart the application process in staging and reopen a saved thread to verify your volume mount.
