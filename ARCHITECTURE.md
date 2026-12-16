# Application boundaries

```mermaid
flowchart LR
 Browser --> Gateway[TLS and SSO]
 Gateway --> Host[FastAPI host]
 Host --> UI[Mounted Arvadio]
 UI --> Metadata[(SQLite metadata and replay)]
 UI --> Worker[Bounded run thread]
 Worker --> Graph[Application graph]
 Graph --> Saver[(Graph checkpoints)]
 Graph --> Tools[Authorized domain services]
 Worker --> Metadata
```

A tenant groups principals. A session authenticates a user. A thread collects related messages. A run is one execution attempt within the thread. A checkpoint is a saver-owned graph snapshot. A deployment owns the identity configuration, worker limits and storage paths.

```mermaid
sequenceDiagram
 Browser->>API: Submit expected execution and request key
 API->>SQLite: Validate ownership and commit admission
 API->>Worker: Start run with principal
 Worker->>SQLite: Append numbered frames
 Browser->>API: Reconnect with Last-Event-ID
 API->>SQLite: Read retained frames or snapshot
 Worker->>Saver: Persist interrupt
 Browser->>API: Approve current interrupt
 API->>Worker: New run checks role and version
 Browser->>API: Request stop
 API->>SQLite: Mark cancellation requested
 Worker->>SQLite: Record cooperative result
 API->>Saver: Reconcile after restart
```

See [decision 001](docs/adr/001-local-coordination.md). The host creates one app per graph and controls its lifespan. Request identity precedes route policy, ownership, file scanning and submission. Worker callbacks can run concurrently. Observer exceptions do not replace the terminal state.
