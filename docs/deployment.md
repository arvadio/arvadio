# Deployment

Start locally with the [CLI](cli.md). For a container, copy the project into a Python 3.12 image, install the sqlite extra and run `claris run examples/recovery.py --host 0.0.0.0 --port 8501`. Mount .claris on persistent storage and expose the service only behind authenticated HTTPS with WebSocket support.

## Ownership

Configure host sign-in before calling serve. Logged-in Streamlit users with a subject are scoped by issuer and subject. Otherwise a random browser token lives in local storage scoped to the URL path. Clearing site data loses anonymous access. A shared browser shares anonymous chats. Without local storage, access lasts one session. Treat browser tokens like credentials. Isolate apps on trusted origins and keep debug off.

Use one process per app with a separate index. Cached agents must be thread-safe and must never hold user-specific credentials or mutable per-user memory. Enforce authorization in the tools and data layer. Process-local locks and limits cannot coordinate replicas.

## Retention

The default index is in memory for InMemorySaver, stateless graphs and runnables. For other savers the default is .claris under the working directory with a filename derived from the absolute script path. Choose an explicit path when moving servers. SQLite supports the standard index. A .json path rewrites the entire index on each update and suits small demos only.

The index contains hashed owners, thread IDs, titles, timestamps, latest status, execution ID, activity, incomplete text and optional debug fields. Without a graph saver it also holds the displayed transcript. Local files are unencrypted. Restrict filesystem permissions and exclude .claris and custom locations from version control. Delete removes the index entry. Purge graph checkpoints and backups under your own retention policy. Store secrets in the host secret manager.

## Larger applications

The sidebar reads summaries and displays 50 conversations per page. The transcript starts with 100 messages and lets the reader load older turns. Full checkpoint retrieval still depends on graph size. Use a graph-level summarization or trimming policy for long histories. Partial output writes are coalesced over 50 ms intervals.

The default max_workers is 32 jobs per app process. Also set max_active and requests_per_minute to bound each owner. Busy submissions receive a retry message. These limits apply independently per process.

SQLite index files use adjacent .locks directories for per-conversation operating system locks. Processes on the same host must share the same canonical index path, graph saver and trusted local filesystem. A second process can observe streaming progress. Cancellation belongs to the process running the job. Memory and JSON indexes are single-process. Do not rely on these locks across network filesystems or separate hosts. Multi-host deployments require external coordination, a shared durable saver and shared owner authentication.
