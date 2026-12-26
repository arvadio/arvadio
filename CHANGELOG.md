# Arvadio 0.11.1

Upgrade with `python -m pip install --upgrade arvadio==0.11.1` or `uv add arvadio==0.11.1`. Restart the server after upgrading.

- **Migration.** If your app relied on automatically added display instructions or a second model request after an error, review the changes below. Compare the same saved conversation before and after upgrading.
- Register application components with `ComponentRegistry`, customize the chat with `Playground` and check generated records with `Display.verify_display`.
- Inspect local server stream timing with `--debug`. Required number fields without defaults now start blank. The simple display contract rejects inconsistent table columns and duplicate form labels.
- New guides cover connecting agents, choosing storage, diagnosing failures and testing displays. [Read the migration guide](https://arvadio.github.io/versions/).

- Local clients receive native text events independently of draft writes. SSE clients must preserve opaque event IDs and handle replacement snapshots.
- The display wrapper leaves system instructions with the developer. Review the suggested text at startup or with `arvadio prompt components` or `arvadio prompt full`.
- Text-only retry after a failed display requires explicit consent through `Display(retry_without_ui=True, mode="components")`.
- Optional OpenAI Agents and LlamaIndex streaming adapters have local SDK tests. Hosted inference remains unverified.

# Arvadio 0.11.0

- Full mode offers user-run custom HTML, CSS, SVG, canvas and JavaScript previews. Existing full-mode apps should review the expanded capability and token cost. Switch to components or deny ui:custom_app to exclude it.
- Normalize missing display schema versions and handle nested provider stream rejections with bounded text recovery.
- Link directly to bug reports from the development server. Include runtime, debugging and custom app guides in the offline reference.
- No new runtime dependencies. To roll back, stop the server, restore your pre-upgrade storage snapshot and pin arvadio==0.10.1.

# Arvadio 0.10.1

- Wrap a model with `arvadio.ui(model)` and set the UI mode once in `serve`. Existing explicit helpers remain supported.
- Keep registered tunnels open when local DNS cannot verify them. Show shutdown progress and export guides offline with `arvadio docs --export arvadio.md`.
- Explore the offline Meridian graph and its interactive revenue chart.

# Arvadio 0.10.0

- Bind UI tools inside LangGraph with `get_tools` and `invoke_ui`. Preserve text on rendering errors and distinguish configuration failures from workflow errors.

- Add PostgreSQL job coordination, split API and worker processes, failover drills and a Locust workload. See [deployment requirements](https://arvadio.github.io/distributed/).
- Enable model-selected controls with `generative_ui="components"`. Ordinary chat remains the default. `full` adds a restricted path animation on compatible browsers. No arbitrary JavaScript runtime is included.
- Add versioned response events, revision-checked field persistence, confirmed form submissions and a separate opt-in rendering model for workflows that control their own model calls.
- Try `examples/interactive.py` and `examples/analytics.py`. See [interactive responses](https://arvadio.github.io/interactive/) for the model contract and measurement conditions.
- Add a same-origin widget, a React hook example, theme settings, an ASGI return option and final-text adapter contracts.

# Arvadio 0.9.0

- First explicitly Apache-2.0 licensed line. Review NOTICE and third-party notices before redistribution. Earlier packages remain unchanged.
- Breaking default change. Development sharing is opt-in. Use --share for temporary links. LAN invites expire after one hour.
- Experimental authenticated ASGI profile, mounted routes, branding, readiness, SQLite run admission, cooperative remote stop, bounded SSE replay and export.
- Python 3.11–3.14. Back up metadata, graph and business stores before upgrading. SQLite gains WAL and ledger tables. Use a matching snapshot for rollback.
- See [operator guidance](https://arvadio.github.io/operations/) and [known limitations](ROADMAP.md). No multi-host guarantee or independent security certification.

# Arvadio 0.8.0

- Share development chats with temporary LAN and Cloudflare links. Use --no-share for private apps.
- Add file_mapper and UploadedFile for turn-scoped PDF and text retrieval.
- Add first LangChain and LangGraph projects, a PDF guide and a framework comparison.

# Arvadio 0.7.0

- Show live tool progress, actionable failure codes and matching server run IDs.
- Add local CLI diagnostics and readable provider and graph errors.
- Replace browser prompts with accessible conversation dialogs and streamline the composer.
- Separate LangChain and LangGraph workflows from Arvadio in the guides. Add the Dispatch sample, provider selection and error reference.

# Arvadio 0.6.0

- Map custom runnable inputs and format final structured outputs with input_mapper and output_mapper.
- Pass server-side runtime context into compiled graphs.
- Test runnable examples in the root-domain documentation.

# Arvadio 0.5.0

- Run a FastAPI app with Uvicorn, or embed it using `arvadio.create_app`.
- Stream replies over SSE to a bundled React and assistant-ui interface.
- Reopen personal LangGraph checkpoints without tying them to a browser profile.
- Detect model output limits and offer continuation on checkpointed graphs.
- Publish a searchable Astro Starlight guide.
