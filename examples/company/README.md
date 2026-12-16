# Customer support reference · Arvadio 0.9 Alpha

A FastAPI product owns a mounted LangGraph assistant, a customer-scoped SQLite lookup, a simulated refund ledger and a human review interrupt. The ledger has a unique key per tenant, customer and order. No provider receives money. Use a transactional outbox and reconcile the provider record before retrying a real payment.

## Reproduce offline

Use the complete Arvadio checkout with Python 3.12. From its root run:

```bash
uv venv
uv pip install -e '.[dev,oidc]'
uv run --no-sync python -m pytest tests/test_company.py tests/test_operations.py
```

The test creates a temporary customer, signs in through an injected test identity, asks about A104, restarts the service, approves the 1200-cent action and repeats the request. Expect one ledger insertion. Removing the test directory removes the sample records. Never use the test identity in a deployment.

## Stage with your identity provider

Copy .env.example to .env at repository root. Configure an issuer with RS256 access tokens and a fixed audience. Use a test account with tenant_id demo, sub alex and roles support and manager. The UI expects a same-origin gateway to authenticate its browser session and inject a verified bearer access token into each request. Do not send tokens to frontend JavaScript. This model permits a manager to approve their own request. Separate-person approval requires your domain service.

```bash
docker compose up --build -d
curl --fail http://127.0.0.1:8501/assistant/ready
```

Serve /assistant/ through a TLS gateway. Limit access to the upstream port and configure trusted proxy addresses explicitly. Never accept forwarded headers from arbitrary sources. See deploy/nginx.conf and https://arvadio.github.io/operations/. Expect a branded chat at /assistant/ and service information at /about. Test an unknown order, decline and approve. For a second client use a separate volume, new issuer settings, BRAND and ACCENT. Do not share unrelated clients' volumes.

```text
HTTPS gateway → FastAPI /assistant/ → identity and policy → graph → customer ledger
                                      ↘ metadata              ↘ graph checkpoints
```

The lock targets Linux Python 3.12. No paid model calls are required. Hosting, identity and backups have separate costs. Stop with docker compose down. Keep volumes until export and restore tests pass. To roll back, use the prior image and matching snapshots of all three databases. Keep customer and refund retention separate from chat removal.
