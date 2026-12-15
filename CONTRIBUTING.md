# Develop Arvadio

Use Node 24 for frontend and documentation changes. Python users install the prebuilt client.

```bash
uv venv
uv pip install -e '.[dev]' playwright
npm ci --prefix web
npm run build --prefix web
uv run --no-sync pytest
uv run --no-sync ruff check src tests examples scripts
uv run --no-sync arvadio run examples/minimal.py --port 3011 --no-browser
```

Run `uv run --no-sync python scripts/browser_smoke.py` from a second terminal with Chromium on PATH. Commit the rebuilt `src/arvadio/static` directory with frontend changes. The smoke test exercises reconnection, text attachments, thread switching, cancellation and mobile layouts.

## Documentation

```bash
npm ci --prefix website
npm run build --prefix website
```

Build for the organization root at https://arvadio.github.io/. Publish only website/dist to the arvadio/arvadio.github.io repository using scripts/publish_docs.sh. The script keeps the source repository separate.

## Publish to PyPI

1. Set the same release version in pyproject.toml and src/arvadio/__init__.py. Run the checks above.
2. Build with `uv run --no-sync python -m build`. Verify both distributions with `uvx twine check --strict dist/*`.
3. In PyPI configure a pending or existing trusted publisher for project arvadio, owner arvadio, repository arvadio, workflow publish.yml and environment pypi. Configure required reviewers for that GitHub environment.
4. Run the **Publish to PyPI** workflow on main with the matching version. It checks the version, rebuilds the client, tests the package, checks the distributions and publishes with OpenID Connect. A normal push does not publish anything to PyPI.
