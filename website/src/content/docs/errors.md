---
title: Error reference
description: Match a failed chat to its server log and resolve provider, graph, database and tool failures.
---
A failed reply includes a short run ID. Find that same ID in the server terminal to identify the failed turn. Open the help link in the response to jump to its error code.

## Reproduce an error locally

This example uses no external service. Send `timeout` to simulate an unreachable dependency, then send `status` to verify recovery.

```python title="app.py"
import arvadio

def check(prompt):
    if prompt.strip().lower() == "timeout":
        raise TimeoutError("Simulated timeout")
    return "The service is reachable."

arvadio.serve(check, title="Diagnostics")
```

**pip environment**

```bash
arvadio run app.py --no-share --debug
```

**uv environment**

```bash
uv run arvadio run app.py --no-share --debug
```

The **NET01** message includes a run ID and a suggested action. Expand Developer details to see where the exception occurred. Debug output omits exception bodies and source lines. File names and function names can still reveal implementation details. Use this switch only on a private machine.

## Startup

| Symptom | First check |
| --- | --- |
| No matching distribution | Follow [current installation instructions](/installation/) and check the Python version. |
| Missing module | Install the named package in the environment running the CLI. Import names and package names can differ. |
| Port in use | Stop your previous process or run `arvadio run app.py --no-share --port 8700`. |
| App file failed to load | Check the reported file and line. Verify the environment variables used by main.py. |
| Personal history requires loopback | Run on 127.0.0.1. Omit personal history on a shared server. |

## MODEL01

**Access rejected.** Confirm that the server process can read the intended provider configuration and that the account has access to this model. Restart the process after changing environment variables. Never paste credentials into chat or a bug report.

## MODEL02

**Request limit reached.** The provider may be throttling requests or enforcing a billing quota. Check the provider console and wait for the limit to reset. For a local Arvadio submission limit, review `requests_per_minute` and `max_active` instead.

## MODEL03

**Resource unavailable.** Verify the model ID, endpoint, deployment name and provider region. Test the model directly with the [provider guide](/providers/).

## MODEL04

**Input rejected.** Check context length, request size and model support for tools or response schemas. Retry with a short plain-text question and no attachment to narrow down the cause.

## NET01

**Connection failed or service unavailable.** An upstream request timed out or the service returned a server error. Check service health and the server’s connectivity. If the browser disconnected during a run, reload the conversation before submitting another request.

## GRAPH01

**Graph step limit reached.** Inspect your loop’s conditional edge and its exit state. Confirm each iteration makes progress. Increasing the recursion limit alone can increase costs.

## GRAPH02

**Invalid state update.** Confirm your nodes return state updates with valid keys. When parallel nodes write to the same channel, define a reducer or use separate keys. See [parallel checks](/langgraph/routing/).

## DATA01

**The result could not be displayed.** Compare your parser schema with the actual model response. Use `output_mapper` for a completed runnable result or `history_mapper` for a graph. Check that the final public row contains assistant text. See [structured output](/langchain/structured-output/).

## TOOL01

**A tool failed.** Inspect its name in Activity. Check the input schema and service permissions. Before resuming a tool that writes to an external system, verify whether the operation already took effect.

## DB01

**Chat storage is unavailable.** Verify the database path, free disk space and directory permissions. For SQLite, close outstanding write transactions. Use a worker-compatible connection with `check_same_thread=False`. Preserve the original database and index when diagnosing corruption.

## RUN01

**Workflow or startup failure.** Use the file location from local debug mode. Reproduce the input against the underlying graph or runnable. Compare that result with the expected public output.

## Report a reproducible problem

Include the error code, run ID, Arvadio and Python versions, and a small example with invented data. Remove prompts, keys, connection strings and private documents before sharing logs. See [troubleshooting](/troubleshooting/) for missing history and interrupted replies.
