# Compatibility

Python 3.11–3.14. See pyproject.toml for dependency ranges and .github/workflows/check.yml for the tested matrix. Use Node 24 to rebuild the web client or documentation. The wheel includes the client. Protocol 1 is experimental.

During the 0.9 series, patch releases target compatible fixes. Minor releases may change contracts and must document migration and rollback. Prefer a warning for one minor release unless an urgent safety change requires immediate action. Maintain the latest published release. No automatic backports. Test checkpoint and application schema changes separately. See [deployment profiles](https://arvadio.github.io/production/).
