---
title: Installation
description: Install Python dependencies with pip or uv and verify the CLI.
---
Use Python 3.11–3.14. The wheel includes the React client. Node.js is required only when developing the frontend.

## Install the current build

The first PyPI release is pending. Use the GitHub commands today. Choose one package manager and run commands inside your project. Git must be installed.

### pip

```bash
python -m pip install "arvadio @ git+https://github.com/arvadio/arvadio.git@main"
arvadio --version
```

### uv

```bash
uv add "arvadio @ git+https://github.com/arvadio/arvadio.git@main"
uv run arvadio --version
```

## PyPI release commands

After Arvadio is published on PyPI, install the release with either command.

```bash
pip install arvadio
```

```bash
uv add arvadio
```

## Choose optional dependencies

| Extra | Use it for |
| --- | --- |
| `agents` | LangChain create_agent, middleware and init_chat_model |
| `sqlite` | LangGraph SQLite and async SQLite savers |
| `agents,sqlite` | Agents with durable personal history |

```bash
uv add "arvadio[agents,sqlite] @ git+https://github.com/arvadio/arvadio.git@main"
```

Install your [model provider](/providers/) separately. For deployment, pin a reviewed Git commit instead of main and check in your lockfile.

## Verify your environment

```python title="app.py"
import arvadio

def check(prompt):
    return f"Arvadio {arvadio.__version__} received your message."

arvadio.serve(check, title="Connection check")
```

Run `arvadio run app.py` or `uv run arvadio run app.py`. Send a message. The returned version should match the CLI. If it differs, use `python -m arvadio.cli --version` in the same environment.

[Build your first project](/quickstart/) · [Installation errors](/errors/#startup)
