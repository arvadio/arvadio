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

### Test a release

Open [Publish to PyPI](https://github.com/arvadio/arvadio/actions/workflows/publish.yml), choose **Run workflow**, select **main** and enter the version in `pyproject.toml` without a leading v. Leave **Upload to the real PyPI** unchecked. This works before PyPI is configured.

The workflow builds the web client and both Python distributions, installs the wheel, verifies its version and bundled assets, and runs the tests. Download **distributions** from the run summary. The publish job should say **Skipped**.

### One-time setup

1. In [GitHub Environments](https://github.com/arvadio/arvadio/settings/environments), create or select `pypi`. Restrict deployments to `main`. Consider a required reviewer if your plan supports it.
2. For a first release, open [PyPI Publishing](https://pypi.org/manage/account/publishing/) and add a pending GitHub publisher. For an existing project, open its **Publishing** settings instead.

| PyPI field | Value |
| --- | --- |
| PyPI project name | `arvadio` |
| Owner | `arvadio` |
| Repository name | `arvadio` |
| Workflow name | `publish.yml` |
| Environment name | `pypi` |

GitHub uses OpenID Connect for this workflow. No PyPI API token or repository secret is needed. A pending publisher does not reserve a project name.

### Publish a version

Set matching versions in `pyproject.toml` and `src/arvadio/__init__.py`, update the changelog and merge into main. Run **Publish to PyPI** on main with the exact new version and check **Upload to the real PyPI**. Approve the deployment if prompted. This rebuilds and tests the selected revision before uploading. Ordinary pushes and tags never publish.

Verify the files on [PyPI](https://pypi.org/project/arvadio/) and install the exact release in a fresh environment, for example `python -m pip install arvadio==0.8.0`. PyPI does not allow reusing uploaded filenames. Increment the version for any replacement release.

## Google Search Console and AI documentation

Add the URL-prefix property `https://arvadio.github.io/` in [Google Search Console](https://search.google.com/search-console/). Choose HTML file verification. Save Google's exact verification file under `website/public/` in this repository, commit and publish the site. Confirm the file opens at the root URL, then click **Verify**. Keep it in the source tree because each deploy replaces generated files. Alternatively set `GOOGLE_SITE_VERIFICATION` to the HTML tag's content value on every documentation build.

In **Sitemaps**, submit `sitemap-index.xml`. In **URL inspection**, test the live homepage and request indexing. Monitor the Pages and Performance reports for indexing errors and searches for Arvadio.

The website build creates `llms.txt`, `llms-full.txt` and per-page Markdown from published guides. Run `python scripts/check_site.py` after building to check the sitemap, structured data and AI exports. These files help readers and retrieval tools access current examples. Crawling, indexing and model training depend on each provider.

## Review and sign-off

Use a focused topic branch. Include runnable tests, documentation, compatibility, data-handling and rollback notes. Review generated changes manually and verify third-party provenance. Sign each contribution with `git commit -s` to certify the [Developer Certificate of Origin 1.1](https://developercertificate.org/) under Apache-2.0. Only sign work you have authority to contribute. Maintainers triage by impact and reproducibility, request human review and follow [governance](GOVERNANCE.md) and the [release checklist](RELEASING.md).
