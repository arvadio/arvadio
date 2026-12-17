---
title: Your first LangGraph app
description: Follow one message from START to END and return a reply.
---
Build a greeting in a new folder with [Arvadio installed](/installation/). This example works offline. A graph lets you choose which function runs next.

## 1. Draw the route

`START → greet → END`

**State** is the information the graph carries. **Nodes** are functions that read and update it. **Edges** connect those functions. Here the state contains a list of messages and there is just one node.

```python title="main.py"
from langchain_core.messages import AIMessage
from langgraph.graph import START, END, MessagesState, StateGraph

def greet(state: MessagesState):
    name = state["messages"][-1].content
    return {"messages": [AIMessage(content=f"Hello, {name}!")]}

builder = StateGraph(MessagesState)
builder.add_node("greet", greet)
builder.add_edge(START, "greet")
builder.add_edge("greet", END)
graph = builder.compile()

if __name__ == "__main__":
    result = graph.invoke({"messages": [("user", "Asha")]})
    print(result["messages"][-1].content)
```

Run `uv run python main.py`. Expect `Hello, Asha!`. The index `-1` selects the latest message. `MessagesState` merges the returned reply into the conversation. `compile()` turns the drawing into something you can run.

## 2. Send a message from the browser

```python title="app.py"
import arvadio
from main import graph

arvadio.serve(graph, title="Welcome", placeholder="Enter your name")
```

Run `uv run arvadio run app.py --no-share` (pip users can run `arvadio run app.py --no-share`). Enter `Mina`. Arvadio supplies the user message and displays `Hello, Mina!`.

## 3. Try a small change

Replace `Hello` with `Welcome` in the node, restart and try again. The interface stays the same. For a graph that remembers earlier turns, add a [checkpointer](/memory/savers/). For a graph that picks between paths, see [routing](/langgraph/routing/) and the [LangGraph quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart).

## Interactive tools

For the Groq streaming fix and a complete SQLite example, see [model diagnostics](/diagnostics/). Version 0.11.0 includes nested-error fallback.

**Requires Arvadio 0.11.0 or newer.** Choose one upgrade command.

```bash
python -m pip install -U "arvadio==0.11.0"
```

```bash
uv add "arvadio==0.11.0"
```

Verify the environment that runs your app with `python -c "import arvadio; print(arvadio.__version__, arvadio.ui)"`. In a uv project, prefix this command with `uv run`. See the [source signatures](/signatures.md).

For a working offline example, run `arvadio run examples/graph_ui.py --no-share` in the [repository checkout](https://github.com/arvadio/arvadio). Choose **Loan calculator**, edit the term and reload. Send “Sales dashboard” in the same conversation to render a chart and filterable table.

### One model call inside the graph

Suppose your project exports a tool-capable LangChain chat model named `llm` from `models.py`. Wrap the model once and choose the mode only in serve. No separate `ui_model` is needed.

```python
import arvadio
from langgraph.graph import START, END, MessagesState, StateGraph
from langgraph.checkpoint.memory import InMemorySaver
from models import llm

model = arvadio.ui(llm)

def chat(state: MessagesState):
    answer = model.invoke(state["messages"])
    return {"messages": [answer]}

builder = StateGraph(MessagesState)
builder.add_node("chat", chat)
builder.add_edge(START, "chat")
builder.add_edge("chat", END)
app = builder.compile(checkpointer=InMemorySaver())
arvadio.serve(app, generative_ui="components")
```

Ask “Show a loan calculator for $12,000 at 5% over two years.” Change `generative_ui` to `"full"` for a motion example such as “Animate a point following a curved path.” Full mode includes components and a numeric motion tool plus [custom browser apps](/interactive/#custom-apps) on supported clients. Keep the default `"off"` for text-only apps. The in-memory saver loses state after shutdown.

`arvadio.ui` binds the permitted definitions and preserves a validated result in the returned AIMessage metadata. Return the entire message in state. Converting it to `answer.content` loses the widget. On the next turn the provider sees a normal assistant message with no outstanding display tool request. The server checks the component types again before emitting UI events. One valid answer takes one model call.

In 0.11.0 a rejected schema or malformed arguments can trigger one additional text-only call if no usable text exists. In development this requires explicit [retry consent](/interactive/#recovery-and-migration). The helper retries only the model. A completed graph or business action is never repeated for rendering. Open Activity for `UI01`. For debugging, run locally with `arvadio run app.py --debug --no-share`. See [UI fallback](/errors/#ui01).

### Example with ChatGroq

Install `langchain-groq`, set `GROQ_API_KEY` on the server and save this as `models.py` for the node above. Use a model with tool support that is available in your account.

```python
from langchain_groq import ChatGroq

llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0)
```

If the provider returns HTTP 400 with `tool_use_failed`, the helper can ask for text without the rejected schema. Authentication and rate-limit errors are reported separately. For a different provider, replace only the model construction.

### Bind tools yourself

Use the following forms when your node owns the prompt and tool routing.

```python
from arvadio import tools as arvadio_tools, get_tools
from langchain_core.messages import SystemMessage, ToolMessage

components_llm = llm.bind_tools(arvadio_tools)
full_llm = llm.bind_tools(get_tools(mode="full"))
# Existing project tools can share the same model call.
combined = llm.bind_tools([*my_tools, *get_tools()])
```

The exported list is the default components catalog. `get_tools` returns fresh definitions. When called inside a served node, it respects the active mode, client support and permissions. For per-request permissions, bind inside the node. A model bound at module import always sees its static definitions even if a particular client cannot render them.

Use a system message like this in the final response node.

```python
instruction = SystemMessage(content=(
    "Answer in concise plain text that makes sense on its own. "
    "For a useful chart, form or calculator call render_ui once. "
    "Use create_mini_app only for a numeric motion path when available. "
    "Use create_custom_app for bespoke HTML with inline scripts. Keep code out of chat text. "
    "Keep display calls separate from business tool calls."
))

def display(state: MessagesState):
    reply = components_llm.invoke([instruction, *state["messages"]])
    receipts = [
        ToolMessage(content="Display request received.", tool_call_id=call["id"])
        for call in reply.tool_calls
        if call["name"] in {"render_ui", "create_mini_app", "create_custom_app"}
    ]
    return {"messages": [reply, *receipts]}
```

Route this display node to END. Substitute `full_llm` for `components_llm` when serving with `generative_ui="full"`. Arvadio reads the last assistant message before the receipts. Each receipt pairs with its original call ID, so a saved chat can continue on providers that require tool results. Do not send these display calls to LangGraph's business ToolNode. If using `combined`, route business calls to their registered handlers and finish those steps before the display node. A receipt is never authorization to execute an action.

With manual binding, a provider can reject the request before your node returns anything. Use `arvadio.ui` in the final node for automatic recovery. For a LangChain pipeline, return the AIMessage directly from the last step, for example `chain = prompt | components_llm`. A string output parser discards tool calls.

## Three examples to try

1. Enter Asha to trace a greeting through the first graph.
2. In Meridian choose Show revenue trends. Keep the entire assistant message to display the chart.
3. With a tool-capable model and full mode ask for an animated point on a curve. If you see text, check client support and Activity.
