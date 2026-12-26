---
title: Error reference
description: Match a failed chat to its server log and resolve provider, graph, database and tool failures.
---
[Follow a real provider failure through Activity, the terminal and checkpoint state](/diagnostics/)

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

<!-- messages:start -->
**Messages in the development branch**

- `The model service rejected the API key. Check the key in your server environment and restart the app.`
- `The service denied access. Check that your account can use the selected model or tool.`
<!-- messages:end -->

**Access rejected.** Confirm that the server process can read the intended provider configuration and that the account has access to this model. Restart the process after changing environment variables. Never paste credentials into chat or a bug report.

## MODEL02

<!-- messages:start -->
**Messages in the development branch**

- `The service reached a request or usage limit. Wait a moment and check your account quota before trying again.`
<!-- messages:end -->

**Request limit reached.** The provider may be throttling requests or enforcing a billing quota. Check the provider console and wait for the limit to reset. For a local Arvadio submission limit, review `requests_per_minute` and `max_active` instead.

## MODEL03

<!-- messages:start -->
**Messages in the development branch**

- `The service couldn’t find the requested resource. Check the model name and service URL.`
<!-- messages:end -->

**Resource unavailable.** Verify the model ID, endpoint, deployment name and provider region. Test the model directly with the [provider guide](/providers/).

## MODEL04

<!-- messages:start -->
**Messages in the development branch**

- `The model rejected its input. Check the context length, tool definitions and accepted message types.`
- `The provider rejected a tool call. Check the tool schema and wrap the final chat model with arvadio.ui(model).`
<!-- messages:end -->

**Input rejected.** Check context length, request size and model support for tools or response schemas. Retry with a short plain-text question and no attachment to narrow down the cause.

## NET01

<!-- messages:start -->
**Messages in the development branch**

- `The service didn’t respond. Check your connection and the service status before trying again.`
- `The service is temporarily unavailable. Check its status and try again later.`
<!-- messages:end -->

**Connection failed or service unavailable.** An upstream request timed out or the service returned a server error. Check service health and the server’s connectivity. If the browser disconnected during a run, reload the conversation before submitting another request.

## GRAPH01

<!-- messages:start -->
**Messages in the development branch**

- `The graph reached its step limit. Check the loop’s exit condition and how the last node updates state.`
<!-- messages:end -->

**Graph step limit reached.** Inspect your loop’s conditional edge and its exit state. Confirm each iteration makes progress. Increasing the recursion limit alone can increase costs.

## GRAPH02

<!-- messages:start -->
**Messages in the development branch**

- `A graph node returned an invalid state update. Check its return keys and add a reducer for fields written by parallel nodes.`
<!-- messages:end -->

**Invalid state update.** Confirm your nodes return state updates with valid keys. When parallel nodes write to the same channel, define a reducer or use separate keys. See [parallel checks](/langgraph/routing/).

## DATA01

<!-- messages:start -->
**Messages in the development branch**

- `Check the response schema. Return an assistant message from the graph or map the runnable’s completed result to text.`
<!-- messages:end -->

**The result could not be displayed.** Compare your parser schema with the actual model response. Use `output_mapper` for a completed runnable result or `history_mapper` for a graph. Check that the final public row contains assistant text. See [structured output](/langchain/structured-output/).

## TOOL01

**A tool failed.** Inspect its name in Activity. Check the input schema and service permissions. Before resuming a tool that writes to an external system, verify whether the operation already took effect.

## DB01

<!-- messages:start -->
**Messages in the development branch**

- `Another process is using the database. Finish any open database edits, then try again.`
- `Arvadio can’t open the chat folder. Make sure your account can read and write the folder containing the database.`
- `Arvadio can’t write to the database. Check the file location and make sure the folder is writable.`
- `Arvadio couldn’t read or save chat history. Check the database path and folder permissions before trying again.`
- `Database operation failed. Check connectivity, permissions and the checkpointer configuration.`
- `SQLite can’t read this database. Keep the file, check its path and restore a verified backup if needed.`
- `SQLite won’t let the chat run in a background thread. In main.py, pass check_same_thread=False to sqlite3.connect() and restart the app.`
- `There’s no space left to save this chat. Free up disk space and try again.`
<!-- messages:end -->

**Chat storage is unavailable.** Verify the database path, free disk space and directory permissions. For SQLite, close outstanding write transactions. Use a worker-compatible connection with `check_same_thread=False`. Preserve the original database and index when diagnosing corruption.

## CFG01

**Startup configuration failed.** Read the filename and configuration hint. If `db=conn` conflicts with `--host 0.0.0.0`, follow [private LAN migration](/chat-history/#private-lan). An unexpected `generative_ui` keyword usually means you installed 0.9.0. Check `arvadio --version` and [upgrade to 0.10.0](/first-graph/#interactive-tools).

## UI01

On the development branch, **Application rejected display data** means your [display verifier](/interactive/#verify-display-data-against-a-trusted-source) did not return True. **Application verification failed** means it raised an exception. Compare the proposed records with the authorized source and test the callback in isolation. Keep sensitive records out of logs.

**The model could not produce a usable widget.** Activity shows the exception class, provider status or validation location when available. A Groq `tool_use_failed` response can indicate incorrect arguments. Check the model's tool support, spelling of component types and the [component schema](/ui-component-v1.json). Keep a plain-text answer in the prompt. On a direct model or with `invoke_ui`, Arvadio keeps valid text, or tries once without UI tools when no answer was returned. A second failure surfaces as a model or runtime error. A separate rendering model never replaces a successful graph reply.

For an exception raised inside a manually bound graph, Arvadio cannot retry arbitrary nodes safely. Use [the model helper](/first-graph/#interactive-tools) for recovery at the call site. Local debug logs include stack locations and omit raw provider bodies, credentials and tool inputs.

## RUN01

<!-- messages:start -->
**Messages in the development branch**

- `A calculation divided by zero. Check empty totals and denominators before computing ratios.`
- `Check the failing function’s argument types, required fields and return value. Use local debug mode to find the source line.`
- `Check the last step in Activity. Run the same input directly against your workflow to isolate the failing step.`
<!-- messages:end -->

**Workflow execution failed.** Use the file location from local debug mode. Reproduce the input against the underlying graph or runnable. Compare that result with the expected public output.

## Report a reproducible problem

Include the error code, run ID, Arvadio and Python versions, and a small example with invented data. Remove prompts, keys, connection strings and private documents before sharing logs. See [troubleshooting](/troubleshooting/) for missing history and interrupted replies.

## Three examples to try

1. A launch fails before a URL appears. Check the configuration and filename first.
2. A chat fails after submission. Match its run ID to Activity before changing the model.
3. A chart becomes text. Check UI01 and the provider’s tool support before retrying the same request.

## Inspect a run locally on the development branch

Run `arvadio run examples/interactive.py --debug --no-share` from a checkout. Send **Sales dashboard**. Open **Developer trace** and filter by a step name or status. The drawer shows the latest execution, measured timing, available token counts, display permissions and storage configuration. If the model omits usage, the drawer reports it as unavailable. Counts can be partial when several calls use different providers.

Open **Check a display specification** and select **Validate only**. In the sample chart change the number `4` to the string `"four"`. Look for the row path `spec.props.data[0]`. Restore a numeric value and check again. This calls `POST /api/validate-display?id=…` for your own conversation. It validates a normalized v1 tree against the allowed built-in components. It never invokes the model, runs a business tool, executes a preview or saves the edited JSON.

Open **Shareable report** and review its contents before downloading. The report excludes message bodies, labels, source locations and exception prose. It still contains the run identifier and available counts. Keep it private if those details are sensitive. Closing the drawer restores focus to the trigger.

Local trace diagnostics are held in a bounded process buffer. A restart, eviction or newer execution can remove these details. The local inspector requires SQLite metadata and loopback developer access. A production trace requires separate server authorization.

### UI03 when preparing a secondary display

A custom `Display.project` callback must return a complete string of 1 to 6,000 characters containing more than whitespace. Serialize approved records with `json.dumps`. A dictionary is invalid. If no records are approved for the current user, keep the primary text response and skip visualization. The warning explains when Arvadio skipped the optional model. A different UI03 warning indicates that the default prompt or answer excerpt was truncated. [Control the data sent to the second model](/interactive/#control-what-reaches-a-second-model).

## UI02

The development Inspector records UI02 when the configured intent policy skips display tools. With `intent="explicit"`, prefix a visualization request with `/ui `. If a custom policy returns false, inspect its decision for the exact user request. A text response to an ordinary question is expected. [Review the available tools](/interactive/#components-mode).

## UI03

Use the [projection checks](#ui03-when-preparing-a-secondary-display) to distinguish invalid input from a truncated excerpt. A separate display model must receive only approved data.

## Searching a traceback

Open Search and choose **Paste an error or traceback**. Remove credentials first. The lookup runs in your browser. It matches known error codes, tool names and message fragments. The spelling option expands likely matches. If the result is ambiguous, compare the last exception, failing operation, installed version and provider before changing configuration.

For example, `tool_use_failed`, `render_ui` and `/spec/schema_version` together point to [UI validation](#ui01). Inspect the exact schema sent and the returned arguments. The local Groq SDK regression simulates a provider rejection. It does not establish which hosted model versions reject the schema. HTTP 400 alone cannot identify this failure.

A service response of 401 or 403 can indicate [access problems](#model01), while 429 may indicate [rate limiting](#model02). For timeouts and 5xx responses, check [connectivity](#net01) and confirm whether a business action already ran before retrying. A browser receiving 403 from Arvadio itself needs a separate check of its session and origin.
