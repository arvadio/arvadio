---
title: "Command line"
description: "Run a Python file with project-specific server settings."
---
Run a Python file with project-specific server settings.

## Run the example

From the project directory, run `uv run arvadio run app.py --port 8700 --no-browser` and open http://127.0.0.1:8700.

```python title="app.py"
import arvadio

arvadio.serve(lambda prompt: "Server is ready.", title="Local app")
```

## Commands and flags

| Command or flag | Effect |
| --- | --- |
| arvadio run app.py | Start the script and open a browser on supported desktops |
| --port 8700 | Select an available port |
| --debug | Show local stack locations for startup and run failures. See [error codes](/errors/). |
| --no-browser | Print the URL without opening it |
| --network | Bind to all IPv4 interfaces for a trusted network |
| --host 127.0.0.1 | Bind to a specific address |
| arvadio docs | Open https://arvadio.github.io/ |
| arvadio --version | Print the installed version |

Save defaults in arvadio.toml beside the script. CLI flags override file settings. Explicit values passed to serve take priority. A personal database cannot be combined with a network launch.

## Next steps

[Server configuration](/deployment/) · [Python API](/reference/)
