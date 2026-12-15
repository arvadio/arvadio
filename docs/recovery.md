# Resume interrupted work

When a user returns, Claris looks up their conversation and checks the original graph state. It never resubmits the last question just because a page reloaded.

| What happened | What to do |
|---|---|
| Browser refresh during a run | Return in the same browser. The live worker continues, and the UI reads its partial text. |
| Waiting for a decision | Answer the displayed questions. A new prompt cannot resume an interrupt. |
| A node failed after a checkpoint | Inspect the activity and confirm replay is safe. Resume task continues pending work on the same thread. |
| Server restart during a node | Restore the index and saver, reopen the conversation and choose Continue when work is pending. |
| No pending checkpoint | Review saved messages before deciding whether to send a new request. |

## Design a retry-safe workflow

Split a long job into meaningful nodes. For a billing agent, separate fetching an invoice, checking authorization and issuing the credit. Give the last operation a stable idempotency key accepted by the billing service. A crash after the credit but before the next checkpoint can otherwise repeat that action.

Claris coalesces partial display writes. Some trailing tokens can be lost after a crash. Checkpoints usually cover graph super-steps. Recovery cannot restart at a specific line of Python or a specific token. Cancellation is cooperative and a blocking external call might still finish.

## Verify recovery before deployment

1. Use a disposable record and durable storage for both graph and sidebar.
2. Stop the server after a completed node and before the next one finishes.
3. Restart with the same paths, browser origin and authenticated identity.
4. Open the previous thread. Confirm pending work is offered once and the completed step has not been repeated.

An in-memory saver cannot pass this restart test. See [storage choices](sqlite.md).
