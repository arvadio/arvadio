# Run and configure the server

```bash
claris run ui.py
```

The launcher checks the script syntax, starts a dark Streamlit session and opens the local URL once the health endpoint responds. An app import or provider failure can still occur when the first browser connects. Read the terminal for startup errors.

## Save your defaults

Create **claris.toml** next to ui.py. There is no need to repeat flags when starting the app.

```toml title="claris.toml"
[server]
port = 8501
network = true
open_browser = true
```

Use this configuration only on a trusted LAN. The terminal shows both local and network URLs. Anyone with network access to the port may submit work unless your application enforces authentication. Omit db in shared mode. A personal history launch requires the default network setting of false.

## Commands

| Command | Result |
|---|---|
| `claris` | Show the welcome screen and available commands |
| `claris run ui.py` | Load project defaults and serve the application |
| `claris run ui.py --port 9000` | Override the configured port |
| `claris run ui.py --no-browser` | Keep the browser closed |
| `claris run ui.py --host 127.0.0.1` | Override a network configuration for a private session |
| `claris docs` | Open this documentation |
| `claris --version` | Check the installed release |

Desktop runs animate the launch panel. NO_COLOR and redirected output disable motion. The bare command can offer to open the guides once. Remove ~/.claris/welcomed to reset the prompt. Usage reporting is off.
