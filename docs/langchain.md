# LangChain integration

Run `claris run examples/runnable.py`. The runnable receives one string per turn. Use RunnableLambda to map it to your chain’s input keys. Return a string, AIMessage or a dictionary with output, answer, response, content, result or messages. Streaming chunks should be incremental text.

The conversation display lives in process memory unless storage is set. The runnable receives the current prompt only. Implement memory explicitly in your workflow if needed. Callback-aware tools appear in the timeline when the chain propagates its config.

For a pure Python function see examples/callable_chat.py. It sends a claris_status custom event through LangChain and opts into regeneration. Retrying this way invokes the same function with the last prompt and replaces its displayed reply. Only enable it for repeatable, side-effect-free calls.
