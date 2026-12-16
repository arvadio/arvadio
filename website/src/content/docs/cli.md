---
title: "Command line"
description: "Run a Python file with project-specific server settings."
---
Run a Python file with project-specific server settings.

## Run the example

From the project directory, run `uv run arvadio run app.py --no-share --port 8700 --no-browser` and open http://127.0.0.1:8700.

```python title="app.py"
import arvadio

arvadio.serve(lambda prompt: "Server is ready.", title="Local app")
```

## Commands and flags

| Command or flag | Effect |
| --- | --- |
| arvadio run app.py --no-share | Start the script and open a browser on supported desktops |
| --port 8700 | Select an available port |
| --debug | Show local stack locations for startup and run failures. See [error codes](/errors/). |
| --no-browser | Print the URL without opening it |
| --no-share | Disable automatic LAN and Cloudflare sharing |
| --share | Request LAN and Cloudflare links |
| --network | Bind to all IPv4 interfaces for a trusted network |
| --host 127.0.0.1 | Bind to a specific address |
| arvadio docs | Open https://arvadio.github.io/ and print guide links on the source build |
| arvadio docs cli | Open [server flags](/cli/#commands-and-flags) on the source build |
| arvadio docs errors | Open [error explanations](/errors/) on the source build |
| arvadio docs first-graph | Open the [LangGraph guide](/first-graph/#interactive-tools) on the source build |
| arvadio --version | Print the installed version |

Save defaults in arvadio.toml beside the script. CLI flags override file settings. Explicit values passed to serve take priority. For an app using `db=conn`, follow [private LAN migration](/chat-history/#private-lan) before enabling network access.

## Next steps

[Server configuration](/deployment/) · [Python API](/reference/)

## Share a running app

**Version 0.9.0 defaults to localhost.** Version 0.8.0 opens links automatically unless you use `--no-share`. In both versions use `uv run arvadio run app.py --share` to request all three routes. Keep the terminal running while others use the app.

| Terminal row | Who can open it |
| --- | --- |
| Local | Open `http://127.0.0.1:8501` on this computer. |
| Network | Copy the complete HTTP link to a device on the same trusted LAN. A firewall may block inbound traffic. |
| Cloudflare | Copy the complete temporary HTTPS link after the tunnel connects. No deployment or Cloudflare account is required. |

**Treat both share links as private.** Include the entire `#share=` suffix. Anyone with the link can call the app, use its tools and incur provider charges. LAN HTTP is unencrypted. Cloudflare handles tunnel traffic. Separate browser histories do not protect data your own tools return. Stop the server with Ctrl+C to revoke links. Restarting creates new links.

Use `uv run arvadio run app.py --no-share` for private work. To keep this setting in a project, save the following in `arvadio.toml`.

```toml
[server]
share = false
```

Personal database history and debug mode stay local. In 0.9, invitation links expire after one hour or when the process stops. `--share` explicitly requests both links. `--network` alone retains LAN-only mode for trusted networks with an invitation code in 0.9. Avoid explicit public binds for private apps.

### When the tunnel is unavailable

Arvadio looks for `cloudflared` on PATH. On supported Linux, macOS and Windows machines it can download a pinned Cloudflare release on first use, verify its SHA-256 and cache the executable under `~/.arvadio/bin`. If installation fails, [install cloudflared](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/downloads/) and restart. Check outbound network access and Cloudflare’s Quick Tunnel configuration restrictions. Local chat works even if sharing fails.

[Quick Tunnels](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/do-more-with-tunnels/trycloudflare/) are temporary and do not support SSE. The client polls for updates every half second during a remote reply. Local and network connections use SSE. See [deployment](/deployment/) for persistent services.

## Configuration precedence

The launcher reads the `[server]` section in `arvadio.toml` beside the script. It accepts integer `port` and boolean `open_browser`, `network` and `share`. CLI options override file defaults. The CLI sets `ARVADIO_HOST`, `ARVADIO_PORT`, `ARVADIO_BROWSER`, `ARVADIO_SHARE` and `ARVADIO_DEBUG` for the launched script. Direct Python launches can supply those variables without the CLI. Use 1 for enabled and 0 for disabled switches. Explicit host, port, browser and sharing arguments in `serve` take priority. Debug and personal history restrict network access. Configure `network = false` and `share = false` together for private development. Use `create_app` for the strict HTTPS profile.
