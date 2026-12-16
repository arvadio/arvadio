---
title: Installation
description: Install Python dependencies with pip or uv and verify the CLI.
---
Use Python 3.11–3.14. The wheel includes the React client. Node.js is required only when developing the frontend.

## Install the published version

**0.8.0 opens temporary links by default.** Use `--no-share` for private development. The 0.9 Alpha features described in [the migration guide](/versions/) require a source checkout until release.

### pip and venv

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install arvadio==0.8.0
arvadio --version
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. Expect `arvadio 0.8.0`.

### uv

```bash
uv init --bare
uv add arvadio==0.8.0
uv run arvadio --version
```

Skip `uv init` in an existing project. The unpinned commands `pip install arvadio` and `uv add arvadio` select the latest compatible release.

## Choose optional dependencies

| Extra | Use it for |
| --- | --- |
| `agents` | LangChain create_agent, middleware and init_chat_model |
| `sqlite` | LangGraph SQLite and async SQLite savers |
| `agents,sqlite` | Agents with durable personal history |

```bash
uv add "arvadio[agents,sqlite]==0.8.0"
```

With pip use `python -m pip install 'arvadio[agents,sqlite]==0.8.0'`. Install your [model provider](/providers/) separately. For deployment, pin a reviewed Git commit instead of main and check in your lockfile.

## Verify your environment

```python title="app.py"
import arvadio

def check(prompt):
    return f"Arvadio {arvadio.__version__} received your message."

arvadio.serve(check, title="Connection check")
```

Run `arvadio run app.py --no-share` or `uv run arvadio run app.py --no-share`. Send a message. The returned version should match the CLI. If it differs, use `python -m arvadio.cli --version` in the same environment.

[Build your first project](/quickstart/) · [Installation errors](/errors/#startup)
