# Check your project before upgrading

| If you use… | Check |
| --- | --- |
| A Python environment | Arvadio 0.9 supports Python 3.11–3.14. Run `python --version` and `arvadio --version` in the same environment. |
| A LangChain model, agent or chain | Check its input type and output shape against the [integration table](https://arvadio.github.io/compatibility/). Install the model provider separately. |
| A LangGraph checkpointer | Keep the original graph, checkpoint schema and database location available while testing [history](https://arvadio.github.io/chat-history/). |
| Your own browser client | [Protocol 1](https://arvadio.github.io/protocol/) is experimental. Test event replay and approval handling before changing SDK versions. |
| The bundled chat client | Install the wheel directly. Node 24 is only needed to build the web client or documentation from source. |

## Moving an existing app to 0.9

1. Record the old package versions and back up your metadata, graph checkpoints and application database together.
2. Install the new release in a separate environment. Use a copy of the data and a test account. Start with `arvadio run app.py --no-share`. Sharing is opt-in starting in 0.9.
3. Open a known conversation, send a message, restart and reopen it. For graphs that pause, resume a harmless test decision. Check that another account can't see the first account's data.
4. If you need to roll back, restore the old application and matching database snapshots together. [Recovery guide](https://arvadio.github.io/operations/)

Patch releases in the 0.9 series aim to preserve behavior. Minor releases may change APIs and defaults. Check the [changelog](CHANGELOG.md) and [migration guide](https://arvadio.github.io/versions/) before upgrading. Maintenance targets the latest published release. Backports are not guaranteed.

[Declared dependency ranges](pyproject.toml) · [Python test matrix](.github/workflows/check.yml)
