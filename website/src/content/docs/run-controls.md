---
title: "Stop, regenerate and continue"
description: "Cancel an unfinished reply and decide when repeating a turn is safe."
---
Cancel an unfinished reply and decide when repeating a turn is safe.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import time
import arvadio

def report(question):
    for day in ("Monday", "Tuesday", "Wednesday"):
        yield f"{day} checked.\n\n"
        time.sleep(1)  # Simulate waiting for each independent read.

arvadio.serve(report, stream=True, allow_regenerate=True)
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send **Check this week**. Stop after Monday. Start another turn and let all three days finish. On an eligible completed reply try Regenerate.

## How it works

Stop requests cancellation. Blocking work can finish before Python observes the request. It cannot undo a completed API operation. Regeneration is disabled by default. A checkpointer and standard message state are required to replay eligible graph turns. Continue is available for eligible output-limit interruptions and asks for additional generation.

## If it fails

If a button is absent check the turn state and replay eligibility. Never use regeneration to repeat a transfer. Deduplicate writes in the application and check external state before retrying.

## Next steps

[Checkpoint recovery](/langgraph/recovery/) · [Interrupted streams](/debugging/streaming-history/)
