# Get help with Arvadio

| What happened? | First check |
| --- | --- |
| The terminal can't find `arvadio` | Run `python -m arvadio.cli --version` in the environment where you installed it, or `uv run arvadio --version` in your uv project. [Installation](https://arvadio.github.io/installation/) |
| My old chats are missing | Confirm the working directory and database path before creating another database. [Chat history](https://arvadio.github.io/chat-history/) |
| A reply stopped or an error appeared | Copy the error code. Compare it with the [error reference](https://arvadio.github.io/errors/). Test your workflow directly with a sample prompt. |
| The browser works locally but streaming stalls behind a proxy | Check response buffering and timeouts in the [operations guide](https://arvadio.github.io/operations/). |

## Ask for help

[Search existing issues](https://github.com/arvadio/arvadio/issues) using the error code or the name of the option you're using. If you can't find a match, [choose a bug, documentation or feature report](https://github.com/arvadio/arvadio/issues/new/choose).

Include the exact command you ran, the versions from `python --version` and `arvadio --version`, and the smallest example that shows the problem. Replace private records with sample data. A useful description might be “After I select B225 and refresh the page, the conversation disappears. Restarting the server is unnecessary to reproduce it.”

Never post provider keys, cookies, invitation codes, private URLs, customer messages or database files. [Report security concerns privately](SECURITY.md).

Community support is best effort. For a hosted service, contact your application operator first if you need account access, data recovery or urgent incident response.
