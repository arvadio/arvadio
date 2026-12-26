# Harbor · Review a refund request

Ask about order **A104**, restart the service while it waits for approval, then approve the same request twice. The first approval records a simulated refund of $12. The second returns “Already recorded.” No payment service is contacted.

## Run the example tests

Extract [support-desk.zip](https://arvadio.github.io/support-desk.zip) into an empty directory. Work from the folder containing `compose.yaml`. Use Python 3.12. The tests inject a test identity, so you can try this before setting up a login provider.

With uv, run

```bash
uv venv
uv pip install "arvadio[sqlite,oidc]==0.11.1" pytest httpx
uv run --no-sync python -m pytest tests/test_company.py tests/test_operations.py
```

With pip, activate your virtual environment, then run

```bash
python -m pip install "arvadio[sqlite,oidc]==0.11.1" pytest httpx
python -m pytest tests/test_company.py tests/test_operations.py
```

If you are contributing from the full repository, use the [editable developer installation](https://github.com/arvadio/arvadio/blob/main/CONTRIBUTING.md) and run just the pytest command from the repository root. The repository Dockerfile builds your checkout. The standalone ZIP uses the published package.

## Follow the request

Read `tests/test_company.py` beside `examples/company/service.py`. The test starts an HTTPS test client with a sample identity, submits an order and recreates the service using the same temporary database directory. The ledger enforces a unique entry for each tenant, customer and order. Never reuse the test identity for live traffic. A real payment integration also needs provider idempotency keys and reconciliation.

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
