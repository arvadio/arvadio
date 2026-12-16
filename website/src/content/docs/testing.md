---
title: "Test without a provider"
description: "Run the same compiled graph in your test suite and browser with deterministic answers."
---
Run the same compiled graph in your test suite and browser with deterministic answers.

## Run the example

Save both files in one folder. Run `arvadio run app.py --no-share` or `uv run arvadio run app.py --no-share`. Any question should produce **Ready.**

```python title="main.py"
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langgraph.graph import START, MessagesState, StateGraph

def build():
    model = FakeListChatModel(responses=["Ready."])
    graph = StateGraph(MessagesState)
    graph.add_node("answer", lambda state: {
        "messages": [model.invoke(state["messages"])]
    })
    graph.add_edge(START, "answer")
    return graph.compile()

```

## Connect Arvadio

```python title="app.py"
import arvadio
from main import build

arvadio.serve(build())
```

## Check the graph and the HTTP app

Save this file next to `app.py`. In a pip environment run `python -m pip install pytest httpx` and `python -m pytest -q`. With uv, run `uv run --with pytest --with httpx pytest -q`.

```python title="test_app.py"
from fastapi.testclient import TestClient
from main import build
import arvadio

def test_reply():
    graph = build()
    result = graph.invoke({"messages": [("user", "hello")]})
    assert result["messages"][-1].text == "Ready."
    with TestClient(arvadio.create_app(graph)) as client:
        assert client.get("/health").text == "ok"
```

Test a real provider separately with a dedicated account. For a durable app, restart with a test database and check that a previously saved thread still accepts another message.

## Next steps

[Troubleshoot](/troubleshooting/) · [LangChain testing](https://docs.langchain.com/oss/python/langchain/test)

## Three examples to try

1. Use a fixed reply to test the graph without a provider key.
2. Change the expected text temporarily. Confirm the test fails at the assertion you intended.
3. Restore the assertion and run the suite twice to catch accidental reuse of state.
