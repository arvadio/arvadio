# Installation

Use Python 3.11 through 3.14. From the repository root, create an environment and install the checkout.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
claris --version
```

On Windows activate with `.venv\Scripts\Activate.ps1`. A base install with `python -m pip install .` includes Streamlit for rendering, LangGraph for state and langchain-core for callbacks and runnables, and filelock for local worker coordination. The sqlite extra adds a persistent graph saver. The dev extra includes it.

After updating the checkout, use `python -m pip install --upgrade .`. Remove with `python -m pip uninstall claris`. If the command is missing, activate the same environment and check `python -m pip show claris`. See [tested versions](decisions.md).
