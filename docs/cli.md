# CLI

| Command | Result |
|---|---|
| `claris` | Welcome and help |
| `claris --help` | Argument help |
| `claris --version` | Installed version |
| `claris run examples/minimal.py --port 3000` | Start a loopback server |
| `claris docs` | Print the repository guides URL and ask the system browser to open it |

The launcher uses the active Python environment and forwards extra Streamlit options. The default host is 127.0.0.1 and port is 8501. The server runs headlessly with usage reporting off. Claris collects no telemetry.

Interactive desktop sessions can opt to open docs once. Remove ~/.claris/welcomed to reset the prompt. CI and redirected input or output suppress it. NO_COLOR also disables animation. Installing never launches a browser.
