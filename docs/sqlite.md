# Connect a database

Claris reads the saver attached to your compiled graph. The graph decides where to persist messages. You never need to give Claris a second database URL.

## Choose who can see earlier conversations

| Use case | Configuration |
|---|---|
| Shared app or new project | `claris.serve(agent=app)` |
| Private app with existing conversations | `claris.serve(agent=app, db="auto")` |
| Private app with an exported saver | `claris.serve(agent=app, db=checkpoint)` |
| Private app with an exported SQLite connection | `claris.serve(agent=app, db=conn)` |

In all cases start with `claris run ui.py`. When you omit db, Claris still passes the selected thread ID to the original saver. Only conversations indexed for the current owner appear. This is the default for shared databases.

## Personal history

Use this mode only when **every thread in the saver belongs to you**. A database thread ID carries no proof of ownership. Use a private local launch without a reverse proxy or tunnel.

```python title="ui.py"
from main import app
import claris

claris.serve(agent=app, db="auto", title="My Chatbot")
```

The first local browser claims the personal index. A new browser session scans for additional threads. Refresh after another program adds conversations. The sidebar preserves your titles, pins and deletions. Use the original browser profile, host and port to keep access.

For the same result with explicit binding, pass the exact object exported from main.py. Claris checks its identity against the attached saver or its connection. A filename, a URL or an unrelated connection will raise ValueError. Configure a different database in your graph and give it a separate index.

![An existing SQLite conversation continued in Claris](assets/chat.png)

## How discovery works

| Backend | Discovery path |
|---|---|
| Synchronous LangGraph SQLite saver | Queries root thread IDs in the existing connection and loads state through the graph |
| Other synchronous savers | Uses the public list(None) protocol, deduplicates root IDs and calls get_state |
| Asynchronous savers | Uses alist(None) and aget_state on the running async_loop you supply |
| Saver without global listing | Omit db. New Claris chats still use that saver |
| InMemorySaver | Discovery lasts for the process lifetime |

A generic listing can traverse many checkpoints. Use the default owner-scoped mode on large or multi-tenant databases. Database products and custom savers vary in listing support. Test your actual backend before rolling out.

## Where the sidebar lives

The graph owns message history. A small SQLite index under .claris tracks owner, title and execution metadata. Use a stable, separate index file when moving your project.

```python title="ui.py"
import claris
from main import app

claris.serve(agent=app, storage=".claris/support-index.db")
```

Keep the index and graph database together in your backup policy. Never commit them. The legacy --import-sqlite command remains available for older launch scripts.
