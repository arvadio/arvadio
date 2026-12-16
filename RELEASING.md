# Maintainer runbook

For project maintainers with release or site access. A contributor's work ends with a reviewed pull request. The PyPI publisher and Google verification file already exist.

## Prepare a version

1. Review the changelog, upgrade and rollback steps, dependency changes, licensing and notices. Match versions in `pyproject.toml`, `src/arvadio/__init__.py` and both npm packages and lockfiles.
2. Record the commit on `main`. Check the [CI matrix](https://github.com/arvadio/arvadio/actions/workflows/check.yml), browser checks, recovery tests, runnable examples and frontend inventory. Record unresolved limitations.
3. In [Publish to PyPI](https://github.com/arvadio/arvadio/actions/workflows/publish.yml), select `main` and enter the exact new version without `v`. Leave upload unchecked for a dry run. Check the wheel and source archive in the distributions artifact. The publish job should be skipped.
4. Confirm the reviewed revision is still the head of `main`. Run again with upload enabled and review any deployment approval. The workflow rebuilds and tests before uploading. Pushes and tags alone never publish.
5. Compare both published SHA-256 digests with the run summary and check the attestations. Install the exact version in a clean environment, run `arvadio --version` and try the README. Tag the verified revision, attach inventories and update the version guide.

If trusted publishing fails, compare the existing [PyPI project settings](https://pypi.org/manage/project/arvadio/settings/publishing/) against repository `arvadio/arvadio`, workflow `publish.yml` and environment `pypi`. Check [environment restrictions](https://github.com/arvadio/arvadio/settings/environments) and the main branch before retrying. The publisher uses short-lived OIDC credentials. Don't create another pending publisher or add a token to a fork.

For a faulty release, document the impact and issue a corrected version. PyPI filenames cannot be reused. For deployed instances, withdraw traffic, preserve evidence and restore the previous application with its matching database snapshot. Check identity, history and readiness. Reconcile external effects before replaying requests.

## Publish the documentation

From a clean reviewed checkout with Node 24, run `npm ci --prefix website` and `bash scripts/publish_docs.sh`. The script builds, validates and replaces the generated site in `arvadio/arvadio.github.io`. This requires write access to the site repository.

Check the [Pages deployment](https://github.com/arvadio/arvadio.github.io/actions), homepage install commands, search, example downloads and [sitemap](https://arvadio.github.io/sitemap-index.xml). Keep the existing Google verification file in `website/public/`. If indexing fails, inspect the root URL property and `sitemap-index.xml` in [Search Console](https://search.google.com/search-console/). Verify `llms.txt`, `llms-full.txt` and the affected Markdown exports after publishing.
