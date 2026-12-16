# Security policy

Send private reports to hello@adityasarode.com, the project author address in pyproject.toml. Include affected versions, deployment mode, dates and a sanitized description of the impact. Keep customer data, credentials and live systems out of reports. Do not use public issues for confidential reports. Coordinate publication after maintainers have assessed impact and prepared mitigation.

The latest published version is the active maintenance line. No guaranteed response time or backport window exists. The release maintainer coordinates triage, fix review, notification and release notes. If the mailbox is unavailable, request a private contact from the repository owner without describing the issue.

## Trust boundaries

Treat browser input, retrieved documents, file metadata and model output as untrusted. Terminate TLS at a controlled gateway. Validate issuer and audience, isolate service credentials by environment and check authorization at the data source and before each side effect. Restrict worker egress to approved services and isolate parsers with resource limits. Disable development sharing in client environments. Protect the database, file locks, logs, backups and checkpoint storage with the same access policy. See [operations](https://arvadio.github.io/operations/).
