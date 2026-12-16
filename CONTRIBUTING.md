# Contributing to Arvadio

If you're building a chat app, start with [the quickstart](https://arvadio.github.io/quickstart/). This guide is for changing Arvadio itself. You can run the tests and submit a pull request with a normal GitHub account. No model keys, publishing credentials or deployment access are needed.

## Pick a change

| What you're working on | Where to start | How to check it |
| --- | --- | --- |
| A confusing sentence or broken link | `website/src/content/docs/` or the relevant README | Preview the page and follow the corrected steps |
| A CLI option or startup message | `src/arvadio/cli.py` and `terminal.py` | `python -m pytest tests/test_cli.py` |
| Chat history or an existing SQLite database | `store.py` and `migration.py` in `src/arvadio/` | `python -m pytest tests/test_sqlite_import.py` |
| Streaming or cancellation | `src/arvadio/engine.py` and `server.py` | `python -m pytest tests/test_engine.py tests/test_recovery.py` |
| A chat interaction | `web/src/main.tsx` and `web/src/api.ts` | [Browser check](#chat-interface) |
| An integration example | `examples/` and its guide | `python -m pytest tests/test_guides.py` |

For a small correction, open a PR directly. For a new public option, storage change or protocol change, [start a discussion in an issue](https://github.com/arvadio/arvadio/issues/new/choose) with a short example of the API you wish you could call. See [architecture](ARCHITECTURE.md) for the path from a browser request to a Python workflow. Report sensitive problems [privately](SECURITY.md).

## Get a working copy

[Fork Arvadio](https://github.com/arvadio/arvadio/fork), then replace `YOUR-USERNAME` with your GitHub username. Run the commands below from the repository root.

```bash
git clone https://github.com/YOUR-USERNAME/arvadio.git
cd arvadio
git switch -c fix/chat-history
```

Choose a branch name that describes your change. For a typo in Markdown, you can also edit the file directly on your fork. Skip any setup below that your change doesn't need.

## Python library

Use Python 3.11–3.14. An editable install loads your changes from `src/`. The compiled chat client is checked in, so you can run the Python tests without installing Node.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

In PowerShell, replace the activation line with `.venv\Scripts\Activate.ps1`. Alternatively, use `uv venv` and `uv pip install -e ".[dev]"`, then activate the environment as above.

Start with a focused test from the table. For a bug fix, add a test that fails before the fix, then rerun it. Before submitting Python changes, run

```bash
python -m pytest
ruff check src tests examples scripts
```

To try the library with a deterministic reply, run `arvadio run examples/minimal.py --no-share` and send `hello`. Expect `Turn 1 · You said hello`. If your edits seem to have no effect, run `python -c "import arvadio; print(arvadio.__file__)"`. The path should point inside this checkout.

## Documentation

Use Node 24 for the Starlight site. Edit a file under `website/src/content/docs/` and open the address printed by the development server.

```bash
npm ci --prefix website
npm run dev --prefix website
```

Stop the server with Ctrl+C. Build the site and check its links, sitemap and text exports with Python 3.11 or later.

```bash
npm run build --prefix website
python scripts/check_site.py
```

For a runnable guide, give the reader an input and the exact result to look for. Follow [the quickstart source](website/src/content/docs/quickstart.md) for fenced blocks titled `main.py` and `app.py`. With the Python environment active, run `python -m pytest tests/test_guides.py -k quickstart`, substituting your page name. The test executes the example in a temporary directory. If you change the downloadable examples, run `python scripts/package_example.py` and include the updated archives. Leave `website/dist/` out of the PR.

## Chat interface

Complete the Python setup first. Use Node 24 and run these commands in the same activated environment.

```bash
npm ci --prefix web
npm run build --prefix web
python -m pip install playwright
python -m playwright install chromium
arvadio run examples/minimal.py --port 3011 --no-browser --no-share
```

In another terminal, activate the same environment and run `python scripts/browser_smoke.py`. The script opens Chromium, reloads a streaming conversation, attaches a text file, switches chats and stops a reply. Stop the server with Ctrl+C.

Edit `web/src/`, rebuild and restart the server before retesting. Include the rebuilt `src/arvadio/static/` files with your source changes. For a visible change, add before and after screenshots with sample data.

## Open a pull request

1. Review `git status` and `git diff`. Stage only the relevant files. Leave out local databases, credentials, chat logs and virtual environments.
2. Sign off each commit with `git commit -s -m "Describe the change"`. This certifies the [Developer Certificate of Origin](https://developercertificate.org/). Sign only work you have the right to contribute under [Apache-2.0](LICENSE). Review generated code and third-party material yourself.
3. Run `git push -u origin HEAD`. Open a PR from your branch to `arvadio/arvadio:main`. Explain what a user could reproduce before and after, list the checks you ran and mention anything you couldn't test.
4. Push review fixes to the same branch. For changes affecting stored data, describe how existing chats survive the upgrade and what happens on rollback.

Please follow the [code of conduct](CODE_OF_CONDUCT.md). If you're stuck, include a small example in the issue so another contributor can reproduce it.

## Interactive response changes

Run `python -m pytest tests/test_interactive.py` for capability filtering, state restoration and adapter contracts. With Node 24, run `node web/test/calculations.mjs` for the formula engine. For the browser path, launch `arvadio run examples/interactive.py --no-browser --no-share --port 3030` and run `python scripts/interactive_smoke.py` in a second terminal.

[Browse newcomer issues](https://github.com/arvadio/arvadio/labels/good%20first%20issue) or [discuss a project](https://github.com/arvadio/arvadio/discussions). If you tried the quickstart, include the first step that blocked you, your framework versions and what you expected to happen. Share only examples you have permission to publish.
