---
title: Debug a failed model or tool call
description: Reproduce a Groq tool rejection, read sanitized Arvadio diagnostics, distinguish a UI fallback from a fatal failure, and check streaming and SQLite history.
---
Start with the result the person saw. A completed answer with a **UI01** warning means the display path encountered a problem. A failed run means the workflow still needs attention. A short answer with a length warning points to the model’s output budget.

The nested provider error handling, automatic display schema version and additional debug fields on this page are in **Arvadio 0.11.0**. The PyPI 0.10.1 implementation predates these fixes. Check the actual environment before comparing results.

```bash
uv run python -c "import arvadio; print(arvadio.__version__, arvadio.__file__)"
uv pip show arvadio langchain-core langchain-groq langgraph groq
```

To try the release in an isolated test project, install with one of these commands. Recheck your lockfile before adopting it in a team project.

```bash
uv add "arvadio[sqlite]==0.11.0"
```

```bash
python -m pip install "arvadio[sqlite]==0.11.0"
```

## Follow a failure without a provider

```python title="app.py"
import arvadio

def inventory(message: str):
    if message == "timeout":
        raise TimeoutError("Upstream request timed out")
    if message == "format":
        try:
            int("unavailable")
        except ValueError as cause:
            raise RuntimeError("Invalid upstream value") from cause
    return "The stock check completed."

arvadio.serve(inventory, title="Stock check",
              suggestions=["timeout", "format", "retry"])
```

1. Run `arvadio run app.py --no-share --debug`. Choose **timeout**. Find NET01 and the same ten-character run ID in Activity and the terminal.
2. Choose **format**. Inspect Developer details. The outer error describes the operation. The inner error shows where conversion failed. Find the first frame in your own file. Correct the parser or missing-value handling there.
3. Choose **retry**. A later successful turn uses a new execution ID. Compare it to the failed one before correlating logs.

The framework catches run failures at the worker boundary. A startup failure has a file and line instead of a run ID. A request rejected before admission has no execution yet. A browser transport issue can occur after a successful worker completion. Check the [run lifecycle](/runtime/) before replaying a side effect.

## Reproduce the Groq calculator case

Install langchain-groq and provide GROQ_API_KEY in the server environment. Use a private development database. Save the following as main.py.

```python
import sqlite3
import arvadio
from langchain_groq import ChatGroq
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, END, MessagesState, StateGraph

llm = ChatGroq(model="openai/gpt-oss-20b", max_retries=0)
model = arvadio.ui(llm)

def chat(state: MessagesState):
    answer = model.invoke(state["messages"])
    return {"messages": [answer]}

conn = sqlite3.connect("chatbot.db", check_same_thread=False)
builder = StateGraph(MessagesState)
builder.add_node("chat", chat)
builder.add_edge(START, "chat")
builder.add_edge("chat", END)
app = builder.compile(checkpointer=SqliteSaver(conn))
```

Replace the earlier app.py with this launcher. Start it with the same private command.

```python
import arvadio
from main import app

arvadio.serve(app, title="My Chatbot", stream=True, threads=True,
              generative_ui="components")
```

Ask **“Create an interactive loan calculator for $100,000 at 5% interest over 15 years.”** A model can choose text. With a valid calculator response you should see editable inputs and a monthly payment of about $790.79. Edit the term and reload. Then ask another question in the same conversation.

### Why the original request could fail

The original model-facing schema required a protocol field. A provider could reject an otherwise useful call before Arvadio saw it. On main, the model supplies a root ID and type. The renderer copies the spec and adds schema_version 1.0 only when absent. Explicit unsupported versions, invalid identifiers and bad properties still fail. The versioned [wire schema](/ui-component-v1.json) remains strict.

Groq can open a successful HTTP stream and send an error event later. The SDK may attach a 400 status and tool_use_failed code inside the exception body. [feedback.py](https://github.com/arvadio/arvadio/blob/main/src/arvadio/feedback.py) checks the exception, response and structured body. A safe example of the resulting warning is shown below.

```text
UI01 · Run be72577299 · UI fallback · APIError HTTP 400 · tool_use_failed · render_ui · /spec/schema_version missing required field
```

| What happened | What Arvadio does | What to inspect |
| --- | --- | --- |
| Provider rejects a display call before any text | On 0.11.0, the managed path can request one plain answer. Development requires explicit retry consent | Check vendor support and the model-facing schema |
| Provider rejects after emitting text | Keep existing text and skip a second answer | Check whether the text is complete before using it |
| The model returns text plus an invalid component | Keep the usable answer and report validation | Check the first field path, types and allowed components |
| The text retry also fails | Surface the failing execution and its cause | Inspect the final error as well as the preceding UI warning |
| User-bound tool call raises inside an arbitrary node | Propagate the node failure | Move the final display call into the managed wrapper if appropriate |
| Login, quota or transport problem | Handle as a service failure | Check MODEL01, MODEL02 or NET01 |
| A separate visualization model fails | Preserve the completed primary response | Inspect UI01 before changing the graph |

**Development branch.** A provider rejection without usable text normally ends that model call. Use `generative_ui=arvadio.Display(mode="components", retry_without_ui=True)` only if an additional request is acceptable. The retry uses the same messages. A binding with business tools or a forced tool choice is ineligible. [Review the migration details](/interactive/#recovery-and-migration).

The retry bound applies to Arvadio's managed display retry. Your SDK, graph and HTTP client may each have separate retry settings. Confirm those before estimating costs.

### Why a widget can disappear

Check each boundary in order. Use sample data in local debug mode.

1. **Mode.** Confirm the process loaded the intended module. For a compatible client, the debug log identifies the bound model, mode and number of offered types. If the mode is off, a plain model invocation is expected.
2. **Model.** Check whether a display call was returned. A text response with zero calls is different from a rejected call. A finish reason of length means the provider stopped at its output budget. Increasing that budget cannot supply an omitted protocol field reliably.
3. **State.** Return an AIMessage. A string parser or returning only content loses the tool metadata. In a managed successful result, the wrapper moves display calls into response_metadata under arvadio_ui and clears pending display tool calls. An empty list means no usable widget was selected. Metadata can be absent when the wrapper took a plain path.
4. **Persistence.** Use the same thread ID and saver. Read the latest snapshot and inspect counts, without printing the conversation. The sidebar index and the graph checkpoint are separate.
5. **Delivery.** Inspect the completed chat snapshot for surfaces. The renderer checks component support and permissions again. A text-only client receives the text fallback. A graph UI result is normally finalized after the node returns.

```python
def inspect_last(app, thread_id):
    config = {"configurable": {"thread_id": thread_id}}
    state = app.get_state(config)
    messages = state.values.get("messages", [])
    if not messages:
        return {"messages": 0}
    last = messages[-1]
    meta = getattr(last, "response_metadata", {})
    return {
        "calls": len(getattr(last, "tool_calls", [])),
        "has_ui_metadata": "arvadio_ui" in meta,
        "widgets": len(meta.get("arvadio_ui") or []),
        "finish": meta.get("finish_reason"),
    }
```

### Compare the paths

Use a fresh thread for each trial. Vary one setting at a time. Keep the same question and record the installed versions.

- Direct model: pass llm to serve. Compiled graph: use the wrapper in the node. This separates binding from message persistence.
- Server stream: change stream on serve. This controls publication of partial text.
- Provider stream: change streaming on ChatGroq. LangChain callbacks can also request streaming. Inspect the SDK request in a local test double to verify which path actually ran.
- Offline verification in a checkout: run `python -m pytest tests/test_ui_tools.py tests/test_agent_sdks.py -k "groq or sqlite_version or nested_stream"` after installing development dependencies and langchain-groq.
- Optional live verification: run `python scripts/groq_smoke.py` in the checkout. This sends one synthetic calculator question to Groq and can incur provider charges. The script uses a temporary SQLite saver and distinguishes a calculator from a text-only answer.

## What a developer can see

Normal Activity labels and terminal summaries identify the stage, exception class, code and run when a run exists. For local debug, Developer details shows a filtered exception chain with stack locations. A recovered UI error can be inspected under Developer trace for the current run on the same process. Request identifiers appear only when they match a recognized format. The public summary excludes raw request bodies, generations and stack frames.

Debug messages keep selected diagnostic words and mask other content. Expect some vendor wording to be omitted. This protects prompts that appear inside errors. Third-party SDK logs are independent. Avoid enabling raw request logging with customer data. A hosted service should keep debug off. For a bug report attach the smallest synthetic reproduction, versions, stage, code and whether a text response had begun.
