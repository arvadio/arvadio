---
title: From a message to a streamed reply
description: Trace a Python or LangGraph turn from the React composer through FastAPI, worker execution, SSE replay, checkpoint reads and the final chat snapshot.
---
A chat has three different identifiers. The **thread ID** chooses a conversation. An **execution ID** identifies one attempt to answer. The **event sequence** is a position inside that attempt. Reconnecting to a stream uses the last two values. Submitting a new question starts another execution.

## Observe a turn without a model

Install Arvadio, save this file and run `arvadio run app.py --no-share`. This generator yields three pieces slowly enough to see them arrive separately.

```python title="app.py"
from time import sleep
import arvadio

def status(question: str):
    yield "Searching the incident log… "
    sleep(0.2)
    yield "Search recovered at 09:40 UTC. "
    sleep(0.2)
    yield f"Your question was **{question}**."

arvadio.serve(status, storage="incident.sqlite", title="Status desk")
```

Send **Is search back?**. Use your browser’s Network panel to filter for `api/`. Ignore unrelated refreshes. Find the request that submits the question, then follow that execution ID through the response stream. Avoid sharing unedited network captures because they may contain conversation data.

## 1. Startup and the first conversation

[serve and create_app](https://github.com/arvadio/arvadio/blob/main/src/arvadio/__init__.py) validate options before opening a port. The launcher prepares the app and starts Uvicorn. A function becomes a LangChain RunnableLambda. A compiled graph keeps its own saver. The React client is built into the wheel. It requests configuration, lists chats and creates a thread when needed.

[server.py](https://github.com/arvadio/arvadio/blob/main/src/arvadio/server.py) resolves an owner for each API request. A development browser receives a random HTTP-only cookie. The database uses its SHA-256 digest as the owner. A personal catalog uses the local owner. A production identity derives ownership from tenant and subject. Opening another browser profile can therefore show an empty list even if the same database is open.

`POST /api/chats` calls `Store.create(owner)`. It generates a random UUID using `uuid4().hex` and inserts a row with status `new`, an empty execution ID, empty history and the title **New Chat**. The list endpoint filters unused rows. A new chat does not call your model. The first accepted question supplies the graph's `configurable.thread_id` and metadata.

## 2. Admission and execution

`POST /api/run` includes the thread ID, the execution value last seen by the browser and one kind of input. The server checks ownership and validates the request. With a request key it compares a digest of the request with the stored digest. An identical retry returns the existing execution. Reusing that key for different content gives HTTP 409. Never treat a retry as evidence that an external side effect failed.

[Manager.submit](https://github.com/arvadio/arvadio/blob/main/src/arvadio/engine.py) checks the current run, capacity, pending checkpoints and input size. It creates a new execution UUID, records the run and starts a worker or queues a PostgreSQL job. The HTTP response can return before any model token exists.

| Input | What reaches Python |
| --- | --- |
| Ordinary function | Current prompt as a string, unless a mapper transforms it |
| Compiled graph | A new HumanMessage under messages, plus the thread configuration |
| Pending approval | A Command with resume values keyed by interrupt ID |
| Pending work | A continuation with no new user message |
| Regeneration | An eligible earlier checkpoint selected for replay |
| File upload | The question and a tuple of UploadedFile objects go to file_mapper |

## 3. How text leaves the model

[adapters.py](https://github.com/arvadio/arvadio/blob/main/src/arvadio/adapters.py) selects the execution method. A synchronous RunnableLambda uses `stream`. Other runnable streams use `astream` bridged to the consumer. An output mapper needs a complete object, so it waits for invoke or ainvoke. A single returned string cannot be split into genuine provider tokens after the model finishes.

Graph execution requests LangGraph v2 events with subgraphs enabled. An explicit `async_loop` owns asynchronous resources. Graphs with no saver or an in-memory saver use the asynchronous path by default. A synchronous durable saver uses the graph's synchronous stream.

| LangGraph event | Arvadio behavior |
| --- | --- |
| messages | Append visible assistant content. Ignore UI tool chunks, excluded node names and messages tagged nostream. On the development branch, append the native text in order without inserting separators between IDs. |
| values | Keep the latest root state. At completion use the saved snapshot when one exists. |
| custom | A dictionary with type status and a string message becomes a progress item in Activity. |

**PyPI 0.11.0.** The worker batches draft writes at about 50 ms intervals. Short answers can go straight to the completed snapshot. A fast final fragment can be absent from the durable event log even when the saved reply is complete.

**Development branch.** The worker sends text to connected local subscribers immediately. A separate writer stores cumulative snapshots and flushes the tail before the terminal status. The [native delivery guide](/streaming/#native-delivery-on-the-development-branch) explains the differences between the local feed, a remote replica and Quick Tunnel polling.

## 4. How SSE reaches React

For an active same-process execution, the development client subscribes after admission. A live ID such as `live-5` identifies an event on that execution, not a position in the database. A reconnect can use a different server. Always pass the original Last-Event-ID unchanged, handle replacement text and fetch the final snapshot after `done`.

The SQLite [store](https://github.com/arvadio/arvadio/blob/main/src/arvadio/store.py) compares the new partial with the previous one. When the old string is a prefix it emits the suffix as a delta. A rewrite emits replacement text. The following is a simplified wire example.

```text
id: 5
data: {"delta":"Search "}

id: 6
data: {"delta":"recovered."}

data: {"done":true}
```

The client subscribes to `GET /api/events?id=…&execution=…`. FastAPI returns a streaming response. The SQLite store reads up to 16 frames per batch and retains up to 128 recent frames per execution. The server uses the Last-Event-ID cursor on reconnect. A gap or cursor ahead of the stored sequence triggers a replacement snapshot with resync. Legacy JSON storage uses a different polling path without the SQLite frame ledger.

[subscribe in api.ts](https://github.com/arvadio/arvadio/blob/main/web/src/api.ts) updates text and Activity separately. It can retry an interrupted SSE connection four times at 1.2 second intervals. It ignores individual UI frames and loads the authorized final chat snapshot at completion. Thus a recorded ui.create frame and a visible widget are separate checkpoints in diagnosis. Quick Tunnels use the client polling path described in [sharing](/cli/#cloudflare).

## 5. Completion and cancellation

For a plain function Arvadio appends the question and assembled answer to chat history. For a checkpointed graph it derives messages from state. A title model may supply a short title on the first successful turn. Without one, the first message supplies up to 60 characters. Manually edited titles take precedence.

Closing a tab only disconnects the reader. Stop asks the server to drain the active execution. A blocking call may return before cancellation takes effect. Inspect external actions before retrying. If a provider signals a length limit, check the output budget separately from transport errors.

## Three experiments

1. Change `stream=False` in the serve call. You still get the full final answer. The provider may still stream internally.
2. Increase both sleeps to three seconds and refresh after the first phrase. Compare the execution ID before and after reconnection.
3. Restart with the same SQLite path and browser profile. Compare the sidebar with a second profile. Then ask a follow-up. A visible transcript alone does not add past turns to a plain function's arguments.

Continue with [saved conversation discovery](/chat-history/), [filtering graph nodes](/streaming/) and the [HTTP contract](/protocol/).
