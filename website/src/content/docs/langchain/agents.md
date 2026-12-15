---
title: "Agents and tool calls"
description: "Attach a LangChain create_agent loop and keep model calls, tool calls and final answers in the same thread."
---
Attach a LangChain create_agent loop and keep model calls, tool calls and final answers in the same thread.

## Run the example

Install `uv add "langchain>=1.7,<2"`. Ask `Count red blue`. The scripted model requests the real word_count tool and then replies **Two words**. Expand Activity to inspect the tool run.

```python title="app.py"
import arvadio
from langchain.agents import create_agent
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from itertools import cycle

@tool
def word_count(text: str) -> str:
    """Count words in the supplied text."""
    return str(len(text.split()))

class DemoModel(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self

model = DemoModel(disable_streaming=True, messages=cycle([
    AIMessage(content="", tool_calls=[{
        "name": "word_count", "args": {"text": "red blue"}, "id": "demo"
    }]),
    AIMessage(content="Two words."),
]))
agent = create_agent(model, tools=[word_count], checkpointer=InMemorySaver())
arvadio.serve(agent, title="Writing assistant")
```

## Use a live agent

After installing langchain-groq and setting GROQ_API_KEY, substitute a model that supports tool calling. Keep the tool and agent definitions.

```python
from langchain_groq import ChatGroq
model = ChatGroq(model="openai/gpt-oss-20b")
```

The scripted model always requests the same tool arguments. A live model chooses its own arguments. Keep permission checks inside your tools. For operations with side effects, add a review step before executing the operation.

## Next steps

[Tools](/langchain/tools/) · [Middleware](/langchain/middleware/) · [LangChain agents](https://docs.langchain.com/oss/python/langchain/agents)
