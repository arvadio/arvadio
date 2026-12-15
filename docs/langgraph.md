# LangGraph integration

Import an already compiled graph or use a cached factory as in examples/minimal.py. A chat graph accepts a messages state with an append reducer and returns an AI message. Claris sends a HumanMessage and supplies configurable.thread_id on each turn. It reads get_state from the original graph. Without a saver the next turn receives only its own input.

The v2 messages stream supplies text, custom carries progress and values supplies the final root state. Callbacks track nested and parallel work, including subgraphs. Name known agents with agent_names. Tag internal model calls nostream and keep private output outside the public messages channel.

Graphs with InMemorySaver or no saver use astream. The default durable path uses synchronous get_state and stream with a thread-safe connection. Pass async_loop to use aget_state and astream on a persistent background loop. See examples/async_sqlite.py for initialization and cleanup.

Use [interrupts](human.md) for user decisions and [checkpoint recovery](recovery.md) for pending work. See the [LangGraph streaming guide](https://docs.langchain.com/oss/python/langgraph/streaming).

## Custom workflow state

Run `claris run examples/custom_state.py`. Type “invoice” to route to Billing. The input mapper translates each new prompt to the existing graph schema. The history mapper reads the public transcript from checkpoint values, including empty state before the first message. Return a list of pairs with user or assistant as the role and a plain string as the second value. Keep both mappers deterministic. Set stream=False when intermediate model text must stay private.

## Regeneration

Enable allow_regenerate only for workflows whose final node can run again safely. For standard message graphs Claris checks the latest checkpoint’s parent. It must have one pending node, no pending interrupt and a human message at the end. Its visible transcript must match the current transcript minus the final response. Claris continues from that checkpoint ID on the same thread, preserving the previous branch in the saver. Custom mappers, stateless graphs and missing checkpoint history cannot use this feature.
