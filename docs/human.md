# Human-in-the-loop

Run `claris run examples/approval.py`. Submit a draft. Pick Approve and enter `{"edition":2}` in JSON mode. A second question appears because the node calls interrupt twice. Reject completes the first step without another prompt.

Strings appear as questions. Other JSON payloads appear as code. A choices list of scalar values supplies exact radio options. Use format set to json for structured replies. Otherwise text stays text, including whitespace. For an unknown schema, inspect the question and select JSON manually if needed.

Each response is associated with its interrupt ID. Parallel questions must all be answered before submission. Claris sends Command with the ID-to-value mapping on the same thread. A static breakpoint has no question and continues with None. A fresh message cannot answer a pending question.

The interrupted node starts again from its beginning. Keep interrupt order stable and make earlier effects repeatable. See [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts).
