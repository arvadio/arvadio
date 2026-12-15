# CLI

| Command | Result |
|---|---|
| `claris` | Welcome and help |
| `claris --help` | Argument help |
| `claris --version` | Installed version |
| `claris run examples/minimal.py --port 3000` | Start a loopback server |
| `claris docs` | Print the documentation URL and ask the system browser to open it |

The launcher uses the active Python environment and forwards extra Streamlit options. The default host is 127.0.0.1 and port is 8501. Usage reporting is off. Claris collects no telemetry.

Interactive desktop sessions can opt to open docs once. Remove ~/.claris/welcomed to reset the prompt. CI and redirected input or output suppress it. NO_COLOR also disables animation. Installing never launches a browser.

A desktop launch opens the app once the health check succeeds. Use `--no-browser` to suppress it. The animated logo respects NO_COLOR and redirected output. The separate documentation prompt appears only with the bare claris command.

Use `claris run ui.py --network` on a trusted LAN to listen on all IPv4 interfaces and print local and network URLs. Anyone who can reach the port may submit work unless the application enforces authentication. For a private [SQLite import](sqlite.md), use `claris run ui.py --import-sqlite` instead.
