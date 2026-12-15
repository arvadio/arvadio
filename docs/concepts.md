# Core concepts

A browser session lasts until refresh. The owner identifies a returning browser or authenticated subject. The sidebar holds that owner’s conversations. Each conversation uses its own random LangGraph thread ID. Every submission or continuation gets a new execution ID. The worker compares the previous ID before accepting a new submission.

The worker publishes partial text and activity as a run proceeds. A periodic UI fragment reads it. Once the run completes the graph’s messages become authoritative. A separate title model receives up to 60 characters of the first prompt and 160 of the answer. Without it, the first prompt supplies a short title. Manually renamed chats retain their titles.

Pin important conversations from their menu. Search filters titles. Delete hides the entry from future discovery and preserves graph checkpoints. See [deployment](deployment.md) for storage and retention.
