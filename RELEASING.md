# Release checklist

1. Confirm approved licensing, package notice inventory, changelog, migration and dependency review. Set matching Python, frontend and website versions.
2. Run the dependency matrix, installed-wheel, browser, restore and example tests. Review notices and the SBOM. Record tested profiles and unresolved gates.
3. Follow the [PyPI procedure](CONTRIBUTING.md#publish-to-pypi). Keep the protected pypi environment, main-only deployment, release review and short-lived OIDC credentials. Verify published files and attestations before announcing.
4. Tag the tested SHA, attach inventories, publish versioned documentation and check a clean pinned installation. Never reuse release numbers.
5. For rollback, withdraw traffic, preserve evidence, restore the prior application and its compatible database snapshot, then check identity, history and readiness. Reconcile external effects before replaying requests.
