---
title: "How a turn works"
description: "Follow a message from the composer to a Python function and back to the browser."
---
Follow a message from the composer to a Python function and back to the browser.

## Run the example

Save the following function in `app.py`. Run `arvadio run app.py --no-share` or `uv run arvadio run app.py --no-share`. Send `New   York`. The answer is `new york`.

```python title="app.py"
import arvadio

def normalize(prompt: str):
    return " ".join(prompt.split()).lower()

arvadio.serve(normalize, title="Text cleanup")
```

## What receives the prompt?

| You pass | Default input | How the answer is selected |
| --- | --- | --- |
| Function or runnable | Prompt string | Text or visible message content |
| Compiled graph or create_agent | A messages update with a HumanMessage | Public messages from the final state |
| Graph with a custom schema | Your input_mapper result | Ordered pairs from history_mapper |

A thread identifies a conversation. One turn creates a run within that thread. The client subscribes to server-sent events, then reloads the final transcript. Closing the tab disconnects that subscription. The running Python worker can still finish.

The sidebar stores conversation metadata. A function receives just the latest prompt. For multi-turn reasoning, give your graph a checkpointer and a reducer that appends messages.

## Next steps

[Choose a saver](/memory/savers/) or [connect a chain](/langchain/chains/).

## Three examples to try

1. Type “HELLO” and expect lowercase output.
2. Type “A   B” with extra spaces and expect one space.
3. Type a second sentence and observe that a stateless function transforms only that sentence.
