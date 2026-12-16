# How changes are reviewed

Small fixes and documentation improvements can go straight to a [pull request](CONTRIBUTING.md). For changes to public APIs, storage or deployment defaults, [open an issue](https://github.com/arvadio/arvadio/issues/new/choose) first. Describe an application that needs the change and show what its code would look like.

## What reviewers look for

- **User experience.** Can someone reproduce the original problem and verify the fix with sample data?
- **Compatibility.** Will an existing app still start? If the stored format changes, how can the developer migrate or restore it?
- **Data access.** Whose messages, files and tool results can the code read? What happens if two people use the app at the same time?
- **Recovery.** If a run is interrupted, can the user safely retry it?

Reviewers check tests, documentation, provenance and generated files. For a decision that affects several parts of the framework, record the alternatives and trade-offs in [an architecture decision](docs/adr/001-local-coordination.md).

## Who decides?

The [maintainer](MAINTAINERS.md) coordinates release, documentation and integration reviews. The repository owner has final responsibility for deployment defaults, releases, licensing and security response. If a review stalls, summarize the remaining disagreement and evidence on the PR and ask the owner to decide. Use [private reporting](SECURITY.md) for confidential details.

A maintainer handover requires a reviewed change to the maintainer list, explicit acceptance by the successor, organization access and a release rehearsal. The owner rotates publishing and deployment permissions when maintainers leave. Changes to supported versions belong in the changelog.
