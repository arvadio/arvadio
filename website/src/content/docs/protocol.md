---
title: HTTP and streaming contracts
description: Use the Arvadio HTTP API with owner-scoped threads, idempotent submissions, replay cursors, export and cooperative stop.
---
**Protocol 1 · 0.11.1**. [Download OpenAPI](/openapi.json) and [Python signatures](/signatures.md). The wire format can change before 1.0. The bundled [TypeScript client](https://github.com/arvadio/arvadio/blob/main/web/src/api.ts) and [Python example](https://github.com/arvadio/arvadio/blob/main/examples/company/client.py) use relative paths.

```python title="app.py"
import arvadio
arvadio.serve(lambda question: f"Received {question}", share=False, storage="chat.sqlite")
```

Start `arvadio run app.py --no-share`. In a second Python process with httpx installed, keep the client open so the owner cookie survives.

```python
import httpx
from uuid import uuid4

with httpx.Client(base_url="http://127.0.0.1:8501/", headers={"X-Arvadio":"1"}) as c:
    tid = c.post("api/chats").raise_for_status().json()["id"]
    request = {"id":tid, "execution":"", "prompt":"hello"}
    key = {"Idempotency-Key":uuid4().hex}
    run = c.post("api/run", json=request, headers=key).raise_for_status().json()
    with c.stream("GET", "api/events", params={"id":tid, **run}) as events:
        for line in events.iter_lines():
            print(line)
    print(c.get("api/chat", params={"id":tid}).json()["history"])
```

## Requests and retries

Use the same key and identical body when retrying a submission. SQLite scopes it to the owner and thread for the lifetime of that thread. A changed body yields 409. Pass the previous execution ID on each new turn. Resume with `answers` keyed by outstanding interrupt IDs instead of a prompt. Stop with `POST api/stop` and the thread and execution IDs. Inspect `GET api/export?id=…` before deleting a thread.

## State and delivery

```text
new → running → waiting / paused → new run on explicit resume
              → completed / cancelled / timed_out / failed / interrupted
```

`GET api/events` sends JSON fields `delta`, `replace`, `events` or `done`. For SQLite resume with `Last-Event-ID` for the same run. Keep the accumulated text and discard already applied IDs. A gap outside the latest 128 frames returns a replacement snapshot with `resync`. On done, reload the thread for authoritative history. The current run is the stream target. Older IDs finish without replay. JSON metadata lacks durable cursors. Slow consumers read bounded batches. Set proxy buffering off. [Worker limits](/distributed/).

Missing authentication returns 401, policy denial 403, unavailable threads 404, conflicts 409, invalid input 422, shared admission overload 429 and unavailable storage 503. Local worker and rate checks can also return 409. Treat unknown results of external writes as requiring reconciliation.

## Usage export

`GET api/usage?after=0` returns `arvadio-usage-1` records for the authenticated owner, filtered by start time in Unix seconds. This route needs explicit policy access in production. Records include execution, graph version, timestamps, status, callback counts for models and tools, reported input/output tokens and the count of generations with usage metadata. A missing record or zero reported generations cannot establish that a call was free. Chat deletion removes its usage data. Archive authorized aggregates outside the app if required by the client's retention policy.

Production checks the run's model-call, token and tool limits before starting another instrumented call. The token limit depends on previous provider reports. It does not truncate an active generation. Bound provider output separately. Callbacks do not cover arbitrary Python functions or replace authorization in the application. Require `tool:<name>` permission for LangChain tools and validate arguments at the business service.

## Interactive response extension

[Try a model-selected component](/interactive/). The bundled browser sends `X-Arvadio-UI: 1.0` alongside `X-Arvadio: 1`. For motion and [custom HTML previews](/interactive/#custom-apps), the client additionally declares `X-Arvadio-Sandbox: motion-v1`. These headers advertise renderer support and confer no access rights.

1. Create or select an owned conversation and send a regular turn. Read numbered SSE frames on `GET /api/events`. When a complete tree is accepted, the `ui` field carries `ui.create` followed by `ui.complete`. Invalid output can produce `ui.error`. Deduplicate on execution and sequence. Ignore unknown event versions.
2. Fetch `GET /api/chat?id=…` at completion. Match each `surfaces` entry by its zero-based transcript index. Key edits by `message_id` and the root component ID. A reconnect can restore the current snapshot without replaying model calls.
3. Save local input values with `PUT /api/ui?id=…`. Send the full [state envelope](/ui-state-v1.json). Use the revision returned by `ui.patch` for the next write. A 409 means another update won or the conversation is running. Reload the snapshot. Patches are HTTP acknowledgments, not live synchronization between tabs.
4. To submit a form, send `POST /api/run` with the thread `id`, current `execution` and [action](/ui-action-v1.json). Reuse the same `Idempotency-Key` for a transport retry. Confirm the user's intent first. The event supplies untrusted user data to the workflow and cannot authorize business effects.

The [v1 schema](/ui-component-v1.json) describes the common structure. Runtime validation also limits trees to 48 nodes, depth five beneath the root and 32 KiB of serialized JSON. IDs are unique. Form actions belong on the root. A KPI formula is a postfix list of numbers, numeric input IDs and named operators. For example, `["cost", "count", "multiply"]` computes a total. Derived fields cannot reference each other.

This extension uses Arvadio's own protocol. It does not claim wire compatibility with AG-UI, A2UI, MCP Apps or OpenAI chat completions.

## Three examples to try

1. Create a chat and retain its returned ID for later requests.
2. Submit a short prompt and track its run ID separately from the chat ID.
3. Reconnect after a partial stream using the last processed event cursor. Check the final text for duplicates.

<span id="recovery-in-the-development-client"></span>

## Recovery in the 0.11.1 client

The browser posts a turn, then reads its execution over SSE. For an interrupted connection the bundled client reconnects four times. After the fifth failed connection it reads the owner-scoped chat snapshot with GET. It also reads a snapshot when the server reports completion. The snapshot replaces transient text and carries the currently authorized components. A disconnected browser cannot infer cancellation from a closed stream.

Polling starts at 500 ms between successful reads. Failed reads use increasing delays. After five consecutive failures, reopen the same thread and check the last execution before submitting any further action. A read never resends a tool action.

For distributed runs and generated form actions send an `Idempotency-Key` with the original request. Reuse that key only with the same body. The sample React hook handles prompts and approvals. It does not submit generated forms. A key deduplicates admission within the store's retention window. Your business service must enforce its own action identifiers across worker crashes.
