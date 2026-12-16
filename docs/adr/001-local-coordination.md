# 001 — Single-host coordination

Use SQLite transactions for admission and a process-held per-thread file lock for graph writes. The kernel releases locks on process exit. A heartbeat records activity but cannot take a lock from a blocked worker. Operators must terminate a stuck process after investigating external effects. Avoid automatic retries of unknown side effects. SQLite files on network volumes, shared JSON and independently replicated workers are outside this contract.
