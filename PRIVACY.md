# Data handling

The local UI uses a browser cookie for sidebar identity and session storage for the selected thread and optional sharing invitation. These are separate from verified production identity. The app stores titles, timestamps, messages or checkpoint references, current partial output, run identifiers, recent stream frames and optional tool activity. Debug output and logs require access controls. Arvadio has no default analytics exporter. Provider SDKs and enabled tracing integrations have their own policies.

Files are decoded in memory and passed to application code. A mapper, model provider or saver may retain content. The client operator selects location, encryption, retention, consent, processor agreements and deletion procedures. Cloudflare handles traffic when explicitly enabled. Never share confidential data through a development tunnel.

Export the conversation before deletion. SQLite deletion removes the sidebar, run and replay records. Use a production purge hook for checkpoints, vectors and objects. Make the hook idempotent and keep external reconciliation records as legally required. Backups, logs and traces require separate expiry. Restore deletion records before bringing a backup online.
