"""Verify real graph execution and replay with offline LangChain provider doubles."""

import json
import sys

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph

import arvadio
from arvadio.cli import main
from examples.interactive import DemoModel

HEAD = {"X-Arvadio": "1", "X-Arvadio-UI": "1.0", "X-Arvadio-Sandbox": "motion-v1"}


def turn(client, prompt, previous=None):
    tid = previous["id"] if previous else client.post("/api/chats").json()["id"]
    r = client.post(
        "/api/run",
        json={
            "id": tid,
            "execution": previous["execution"] if previous else "",
            "prompt": prompt,
        },
    )
    assert r.is_success, r.text
    events = client.get("/api/events", params={"id": tid, **r.json()})
    state = client.get("/api/chat", params={"id": tid}).json()
    assert state["status"] == "completed", state
    return state, events.text


def graph(node):
    return (
        StateGraph(MessagesState)
        .add_node("chat", node)
        .add_edge(START, "chat")
        .compile(checkpointer=InMemorySaver())
    )


def test_exports():
    assert arvadio.get_tools("off") == []
    assert arvadio.tools == arvadio.get_tools("components")
    assert [item["function"]["name"] for item in arvadio.get_tools("full")] == [
        "render_ui",
        "create_mini_app",
    ]
    with pytest.raises(ValueError):
        arvadio.get_tools("unknown")


@pytest.mark.parametrize(
    "mode,prompt,kind",
    [("components", "figure", "loan_calculator"), ("full", "motion", "motion_app")],
)
@pytest.mark.parametrize("helper", [True, False])
def test_graph_native(mode, prompt, kind, helper):
    calls = []

    class LLM(DemoModel):
        def _generate(self, messages, *args, **kwargs):
            calls.append(messages)
            return super()._generate(messages, *args, **kwargs)

    llm = LLM()

    def chat(state):
        messages = state["messages"]
        reply = (
            arvadio.invoke_ui(llm, messages, mode=mode)
            if helper
            else llm.bind_tools(arvadio.get_tools(mode)).invoke(messages)
        )
        return {"messages": [reply]}

    app = arvadio.create_app(graph(chat), generative_ui=mode, ui_model=llm)
    with TestClient(app, headers=HEAD) as client:
        row, events = turn(client, prompt)
        assert len(calls) == 1
        assert row["surfaces"][0]["spec"]["type"] == kind
        assert row["surfaces"][0]["index"] == 1
        assert "ui.create" in events
        if helper:
            row, _ = turn(client, prompt, row)
            assert len(calls) == 2
            assert not any(m.tool_calls for m in calls[1] if isinstance(m, AIMessage))
            assert [s["index"] for s in row["surfaces"]] == [1, 3]


class Rejected(Exception):
    status_code = 400


@pytest.mark.parametrize("wrap", [False, True])
@pytest.mark.parametrize("failure", ["schema", "provider", "broken"])
def test_text_recovery(wrap, failure, caplog):
    calls = []

    class Model(DemoModel):
        def _generate(self, messages, *args, **kwargs):
            calls.append(bool(kwargs.get("tools")))
            if kwargs.get("tools"):
                if failure == "provider":
                    raise Rejected(
                        "Failed to call a function. tool_use_failed private-token"
                    )
                answer = AIMessage(
                    content="Saved answer" if failure == "schema" else "",
                    tool_calls=[
                        {
                            "id": "bad",
                            "name": "render_ui",
                            "args": {
                                "spec": {
                                    "id": "x",
                                    "type": "kpi",
                                    "schema_version": "1.0",
                                    "props": {"unknown": "private-token"},
                                }
                            },
                        }
                    ],
                )
            else:
                answer = AIMessage(content="Plain reply")
            return ChatResult(generations=[ChatGeneration(message=answer)])

    model = Model()

    def node(state):
        return {"messages": [arvadio.invoke_ui(model, state["messages"])]}

    app = arvadio.create_app(
        graph(node) if wrap else model, generative_ui="components", debug=True
    )
    with TestClient(app, headers=HEAD) as client:
        row, events = turn(client, "loan")
        assert row["history"][-1] == [
            "assistant",
            "Saved answer" if failure == "schema" else "Plain reply",
        ]
        assert calls == ([True] if failure == "schema" else [True, False])
        assert "UI01" in json.dumps(row["events"])
        assert "private-token" not in json.dumps(row) + caplog.text + events
        assert not row.get("surfaces") and "ui.error" not in events


def test_cli_configuration(monkeypatch, tmp_path, capsys):
    script = tmp_path / "app.py"
    script.write_text("import arvadio\narvadio.serve(str, db='auto')")
    monkeypatch.setattr(
        sys, "argv", ["arvadio", "run", str(script), "--host", "0.0.0.0"]
    )
    with pytest.raises(SystemExit):
        main()
    error = capsys.readouterr().err
    assert "CFG01" in error and "RUN01" not in error and "#private-lan" in error
    seen = []
    monkeypatch.setattr("arvadio.cli.open_url", seen.append)
    monkeypatch.setattr(sys, "argv", ["arvadio", "docs", "errors"])
    main()
    assert seen == ["https://arvadio.github.io/errors/"]


def test_direct_prebound_keeps_one_schema_and_falls_back():
    calls = []

    class Model(DemoModel):
        def _generate(self, messages, *args, **kwargs):
            calls.append(kwargs.get("tools", []))
            if calls[-1]:
                raise Rejected("tool_use_failed")
            return ChatResult(
                generations=[ChatGeneration(message=AIMessage(content="Text result"))]
            )

    llm = Model().bind_tools(arvadio.tools)
    with TestClient(
        arvadio.create_app(llm, generative_ui="components"), headers=HEAD
    ) as c:
        row, _ = turn(c, "show data")
        assert row["history"][-1] == ["assistant", "Text result"]
        assert [len(call) for call in calls] == [1, 0]


def test_langchain_sequence():
    from langchain_core.prompts import ChatPromptTemplate

    llm = DemoModel().bind_tools(arvadio.tools)
    chain = ChatPromptTemplate.from_messages([("human", "{input}")]) | llm
    with pytest.warns(UserWarning):
        app = arvadio.create_app(chain, generative_ui="components")
    with TestClient(app, headers=HEAD) as c:
        row, _ = turn(c, "sales dashboard")
        assert row["surfaces"][0]["spec"]["type"] == "column"


def test_no_tools_when_client_does_not_support_them():
    def node(state):
        assert not arvadio.get_tools()
        return {"messages": [arvadio.invoke_ui(DemoModel(), state["messages"])]}

    with TestClient(
        arvadio.create_app(graph(node), generative_ui="components"),
        headers={"X-Arvadio": "1"},
    ) as c:
        row, _ = turn(c, "loan")
        assert "Try a loan" in row["history"][-1][1]
        assert not row.get("surfaces")
