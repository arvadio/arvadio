---
title: "Component compatibility"
description: "Choose the adapter that matches the input and output of your component."
---
Choose the adapter that matches the input and output of your component.

## Run the example

Save both files in the same folder. Run `arvadio run app.py --no-share` or `uv run arvadio run app.py --no-share`. Send `red blue`. The two branches return one formatted answer, **2 words · 8 characters**.

```python title="main.py"
from langchain_core.runnables import RunnableLambda, RunnableParallel

chain = RunnableParallel(
    words=RunnableLambda(lambda text: len(text.split())),
    characters=RunnableLambda(len),
)
```

## Connect Arvadio

```python title="app.py"
import arvadio
from main import chain

arvadio.serve(
    chain,
    output_mapper=lambda r: f"{r['words']} words · {r['characters']} characters",
)
```

## Python integration matrix

| Component | Connect it | Example |
| --- | --- | --- |
| Chat model or text generator | Pass as agent | [Models](/langchain/models/) |
| Prompt, sequence, parser | Compose a runnable and map its input | [Chains](/langchain/chains/) |
| Agent and tool execution | Compile with create_agent | [Agents](/langchain/agents/) |
| Middleware and tool policies | Install on the agent | [Middleware](/langchain/middleware/) |
| Retriever, documents, vector search | Format selected fields with output_mapper | [Retrieval](/langchain/retrieval/) |
| JSON, Pydantic, parallel branches | Map the completed result | [Structured output](/langchain/structured-output/) |
| StateGraph, reducers and subgraphs | Pass a compiled graph | [Graph API](/langgraph/graphs/) |
| Functional entrypoint and tasks | Map the entrypoint input and saved state | [Functional API](/langgraph/functional/) |
| Runtime context | Pass shared context to the graph | [Runtime](/langgraph/context/) |
| Interrupts and resume | Compile with a checkpointer | [Human approval](/workflows/) |
| Checkpoints and memory | Use the saver attached to your graph | [Storage](/memory/savers/) |

## Additional component patterns

| Workflow | Integration point |
| --- | --- |
| Loaders, splitters, embeddings and vector stores | Build an index first, then [connect retrieval](/langchain/rag/). |
| Dynamic fan-out or routing | [Send](/langgraph/send/) distributes work and [Command](/langgraph/command/) selects the next node. |
| Shared long-term memory | Access a [LangGraph store](/langgraph/store/) from node runtime. |
| Async database drivers | Keep the connection on its [own running loop](/memory/async/). |
| External tools and MCP | Manage client lifetime on your backend, then pass the resulting LangChain tools to create_agent. Validate schemas, access and timeouts yourself. |
| Agents working in sequence | Compose child [subgraphs](/langgraph/subgraphs/) and expose selected public messages. |
| Provider-specific structured agents | Map structured_response into public chat rows with [custom state](/langgraph/state/). |
| Model fallbacks | Use [runnable fallbacks](/langchain/fallbacks/) for compatible models. |
| Checkpoint replay | Use [recovery and replay](/langgraph/recovery/) only on repeatable steps. |

## Boundaries

Arvadio expects a Python chat entry point. A loader, embedding model, splitter, store or MCP connection belongs inside an application or chain. JavaScript graphs and a remote LangGraph server are outside the native compiled-graph interface. The chat renderer supports text and Markdown. Provider-specific media, arbitrary widgets and specialized tool approval schemas need additional UI work.

The examples use deterministic models and local stores. They do not certify every provider, backend, middleware combination or library version. Verify those in your project before rollout.

## Next steps

[Test your integration](/testing/) · [API reference](/reference/)

## Other Python agents

[Arvadio 0.11.1](/interactive/) accepts a callable adapter that takes your agent and returns an Arvadio-compatible runnable, graph or function. For example, `arvadio.serve(client, adapter=lambda client: lambda text: client.ask(text).answer)` passes only the public answer to chat.

Pass a zero-argument factory to the named adapters below. Arvadio calls it **once per turn**, including a follow-up in the same thread. Return a fresh instance each time. Returning a global mutable agent from the factory can expose one person's conversation to another.

### What happens on the second turn

Suppose you send “Find shipment 873” and then “Where is it now?” The browser displays both exchanges. The named adapter passes only “Where is it now?” to the second SDK call. The saved transcript does not automatically become model context. A provider may still retain state if you configure its own session.

Use a graph with a [checkpointer](/first-graph/) for conversational state. When integrating a framework's own session store, bind the session to both an authenticated identity and a conversation. Do not use the same global session ID across users. Keep expensive, read-only indexes separate from per-turn agent state.

We exercised two turns through the Pydantic AI final and streaming adapters, the LlamaIndex query engine and the OpenAI Agents SDK with local model doubles. We checked the second OpenAI runner input for prior messages and verified that the previous answer stayed in Arvadio's transcript. This does not verify hosted provider behavior. Install your framework separately.

| Call | Contract per turn | Displayed value |
| --- | --- | --- |
| `arvadio.serve(build_crew, adapter="crewai")` | `await crew.kickoff_async(inputs={"prompt": text})` | `result.raw` |
| `arvadio.serve(build_team, adapter="autogen")` | `await team.run(task=text)` | Last message content |
| `arvadio.serve(build_agent, adapter="pydantic_ai")` | `await agent.run(text)` | `result.output` |
| `arvadio.serve(build_agent, adapter="pydantic_ai_stream")` | `run_stream(text)` and `stream_text(delta=True)` | Text chunks |
| `arvadio.serve(build_query_engine, adapter="llama_index")` | `await engine.aquery(text)` | `result.response` |
| `arvadio.serve(build_agent, adapter="openai_agents")` | `await Runner.run(agent, input=text)` | `result.final_output` |

For example, run a streaming Pydantic AI assistant offline with `pip install pydantic-ai-slim` and Arvadio 0.11.1.

```python
import arvadio
from pydantic_ai import Agent
from pydantic_ai.models.test import TestModel

def build_agent():
    return Agent(TestModel(custom_output_text="Your reservation is confirmed."))

arvadio.serve(build_agent, adapter="pydantic_ai_stream")
```

Use the streaming adapter for plain text only. Pydantic AI delta streaming skips result validators. Choose the final-output adapter when validation must complete before display. Use custom callables for typed results. Native checkpoints, approvals and tool traces remain framework-specific. The SDK tests use local model implementations. CrewAI and AutoGen use contract fixtures.

## Three examples to try

1. Try the plain Python function with “shipping”. Expect one word and eight characters.
2. Pass two words to check how whitespace affects the counts.
3. Replace the counter with your own adapter. Verify the final text with a fixed response before enabling provider streaming.

<span id="native-sdk-streams-in-development"></span>

## Native SDK streams

These opt-in adapter names require Arvadio 0.11.1. Use a fresh agent or engine per turn. Each SDK controls its own credentials, tools, memory and guardrails.

```python
import arvadio
from main import build_agent
arvadio.serve(build_agent, adapter="openai_agents_stream", stream=True)
```

The adapter calls `Runner.run_streamed` once. It forwards public text and refusal deltas, skips raw reasoning and tool arguments, and uses the final output if there were no text deltas. Only use this path when intermediate text is safe to display. If you must wait for a final guardrail, structured result or handoff, use `openai_agents` with a suitable final-output policy.

```python
import arvadio
from main import index

def build_engine():
    return index.as_query_engine(streaming=True)

arvadio.serve(build_engine, adapter="llama_index_stream", stream=True)
```

For LlamaIndex, the adapter awaits `aquery` and consumes the asynchronous response generator. Engines returning a plain response provide one final text update. Pydantic AI's `pydantic_ai_stream` requests text deltas without a debounce interval. These paths have local SDK tests with in-process models. Hosted inference, arbitrary handoffs and every provider version remain unverified.
