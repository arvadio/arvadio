---
title: Installation
description: Install Python dependencies with pip or uv and verify the CLI.
---
Use Python 3.11–3.14. The wheel includes the React client. Node.js is required only when developing the frontend.

## Install the published version

The official distribution is [arvadio on PyPI](https://pypi.org/project/arvadio/). The package name, Python import and command are all `arvadio`. Check the [PyPI release metadata](https://pypi.org/pypi/arvadio/json) for the latest published version and supported Python versions.

**0.11.1 starts privately.** If upgrading from 0.8.0, use `--no-share` until the new version is installed. See [the migration guide](/versions/) before opening existing data.

### pip and venv

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install arvadio
arvadio --version
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. Check the installed version against [the migration guide](/versions/).

### uv

```bash
uv init --bare
uv add arvadio
uv run arvadio --version
```

Skip `uv init` in an existing project. The unpinned commands `pip install arvadio` and `uv add arvadio` select the latest compatible release.

## Need interactive UI tools?

If `generative_ui` raises an unexpected keyword error, check the installed package with `python -c "import arvadio; print(arvadio.__version__, arvadio.__file__)"`. PyPI 0.9.0 predates these features. See the [installation and graph example](/first-graph/#interactive-tools) for `get_tools`, `invoke_ui`, `ui_model` and the new CLI topics.

## Choose optional dependencies

| Extra | Use it for |
| --- | --- |
| `agents` | LangChain create_agent, middleware and init_chat_model |
| `sqlite` | LangGraph SQLite and async SQLite savers |
| `oidc` | Verify bearer tokens in a mounted FastAPI service |
| `telemetry` | OpenTelemetry metrics and traces with your application’s SDK |
| `agents,sqlite` | Agents with durable personal history |

```bash
uv add "arvadio[agents,sqlite]"
```

With pip use `python -m pip install 'arvadio[agents,sqlite]'`. Install your [model provider](/providers/) separately. For deployment, pin the release you tested and check in your lockfile.

## Verify your environment

```python title="app.py"
import arvadio

def check(prompt):
    return f"Arvadio {arvadio.__version__} received your message."

arvadio.serve(check, title="Connection check")
```

Run `arvadio run app.py --no-share` or `uv run arvadio run app.py --no-share`. Send a message. The returned version should match the CLI. If it differs, use `python -m arvadio.cli --version` in the same environment.

[Build your first project](/quickstart/) · [Installation errors](/errors/#startup)

## Three examples to try

1. Run python -c "import arvadio" inside the active environment. Success prints nothing.
2. In a uv project compare uv run arvadio --version with the version in the lockfile.
3. After upgrading, restart your running process. Python keeps an already imported module in memory.
