# Install Claris

Use Python 3.11–3.14. Install Claris in the same environment as your application so it can import your graph and provider packages.

## Create an environment

Skip this step if your project already has an active virtual environment.

```bash
python -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`.

## Install the current build

The 0.4 API is available from GitHub. These commands need Git. For a reproducible deployment replace main with your tested commit SHA and lock the resolved dependencies.

```bash
python -m pip install --upgrade "claris @ git+https://github.com/adityassarode/claris.git@main"
```

For SQLite persistence install the optional LangGraph SQLite saver with the same command using the sqlite extra.

```bash
python -m pip install --upgrade "claris[sqlite] @ git+https://github.com/adityassarode/claris.git@main"
```

For other databases, install the saver package required by your graph. Provider SDKs are separate so you can choose a model without installing unrelated dependencies.

## Using uv

Run this from the directory containing your project's pyproject.toml. The sqlite extra includes the LangGraph SQLite saver. Claris 0.4.1 supports Rich 15.

```bash
uv add "claris[sqlite] @ git+https://github.com/adityassarode/claris.git@main"
uv run claris --version
uv run claris run ui.py
```

If your lockfile already points to an older main commit, run `uv lock --upgrade-package claris` and then `uv sync`.

## Verify

```bash
claris --version
python -m pip check
```

Expect version 0.4.2 for the features in this guide. If the version differs, compare `python -m pip show claris` with the active environment. Run `python -m claris.cli --version` to bypass an older command on your PATH.

To remove the package run `python -m pip uninstall claris`. This leaves your data files in place. Continue with the [quickstart](quickstart.md).
