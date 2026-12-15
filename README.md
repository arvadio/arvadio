# Claris

*The application framework for AI workflows.*

Claris turns your existing LangChain and LangGraph application into an interactive AI app without making you build the chat UI yourself. Start with one `claris.serve()` call and get streaming, conversations, agent activity, and human-in-the-loop support.

Your graph already knows how to run a workflow. Claris gives people a place to follow it, answer questions and return to unfinished work. It runs in Streamlit and reads conversation history from your existing graph checkpointer.

![Claris chat interface](docs/assets/welcome.png)

See [connect your database](docs/sqlite.md) to discover personal history or [save server defaults](docs/cli.md) to configure LAN access.

## Add Claris to your project

Install the current GitHub version in your application's environment.

```bash
python -m pip install "claris[sqlite] @ git+https://github.com/adityassarode/claris.git@main"
```

If main.py exports your compiled graph, save this as ui.py.

```python
from main import app
import claris

claris.serve(agent=app, title="My Chatbot")
```

Run `claris run ui.py`. The original saver handles each turn. Add `db="auto"` to discover existing conversations only on a private local database. For a shared database keep the owner-scoped default. Read the [complete Groq guide](https://adityassarode.github.io/claris/groq/).

For a LangChain runnable, use a string input and return text or a chat message.

```python
from langchain_core.runnables import RunnableLambda
import claris

claris.serve(agent=RunnableLambda(lambda text: text.upper()))
```

## Follow a run

- Run `claris run examples/tools.py` and enter a paragraph. Expand the timeline to see the editor, word-count tool and custom progress.
- Run `claris run examples/team.py` to see the supervisor dispatch two parallel checks.
- Run `claris run examples/approval.py`, enter a draft and choose Approve. Submit `{"edition": 2}` in JSON mode. Reject ends the review immediately.
- Run `claris run examples/recovery.py` to try SQLite checkpoints. Stop the server during the finish node, restart it and refresh the same browser. Continue pending work only when replaying the node is safe.

In-memory checkpoints disappear on restart. A stream fragment cannot resume execution. A pending node may repeat external effects. Use durable storage and idempotency keys for production.

## CLI and documentation

`claris` prints help, `claris --version` prints the release and `claris docs` opens the documentation. Run `mkdocs serve` for a local searchable copy. See the [guides](docs/index.md), [configuration](docs/configuration.md), [examples](examples/) and [migration notes](CHANGELOG.md).

## Development

Run `python -m pytest`, `ruff check src tests examples`, `mkdocs build --strict` and `python -m build`. Read [Contributing](CONTRIBUTING.md) before changing the execution protocol.

## License and author

No license has been selected. Created by [Aditya Sarode](https://adityasarode.com) · hello@adityasarode.com · [GitHub](https://github.com/adityassarode/claris)

## Test the 0.4 update from a ZIP

Extract the archive and open a terminal in the folder containing pyproject.toml. Use Python 3.12 for the tested configuration.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
claris --version
python -m pytest
claris run examples/minimal.py --port 3000
```

In Windows PowerShell use `.venv\Scripts\Activate.ps1` for activation. The package, command and import name are all `claris`. Until 0.4 is released, installing by name from PyPI can give you the earlier version.

For a larger workflow, try `claris run examples/async_sqlite.py`. Send two turns, regenerate the last reply, restart the server and refresh. Try `claris run examples/custom_state.py` to map application-specific fields into the chat. Read [deployment limits](docs/deployment.md) before running multiple workers.
