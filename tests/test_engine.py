import time

import pytest
from langchain_core.runnables import RunnableLambda
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.types import interrupt

from arvadio.engine import Manager
from examples import approval, minimal, runnable, team, tools


def run(m, t, **args):
    row = m.store.get("alice", t)
    worker = m.submit("alice", t, row["execution"], **args)
    worker.join(8)
    assert not worker.is_alive()
    return m.view("alice", t)


@pytest.mark.parametrize(
    "example,answer", [(tools, "Word count"), (team, "characters"), (runnable, "Hello")]
)
def test_examples(example, answer):
    m = Manager(example.build(), names={"editor": "Editor"})
    t = m.store.create("alice")
    row, _, _ = run(m, t, prompt="a b")
    assert row["status"] == "completed" and answer in row["history"][-1][1]
    events = row["events"]
    if example == tools:
        assert {e["type"] for e in events} == {"agent", "tool", "progress"}
        tool = next(e for e in events if e["type"] == "tool")
        assert tool["parent_run_id"] == events[0]["run_id"] and "details" not in tool
    if example == team:
        assert len(events) == 4 and all(e["status"] == "completed" for e in events)


def test_streaming():
    graph = minimal.build()
    m = Manager(graph)
    t = m.store.create("alice")
    w = m.submit("alice", t, "", prompt="hello")
    with pytest.raises(ValueError):
        m.submit("alice", t, "", prompt="hello")
    with pytest.raises(PermissionError):
        m.view("bob", t)
    with pytest.raises(PermissionError):
        m.cancel("bob", t, "")
    chunks = []
    while w.is_alive():
        row = m.view("alice", t)[0]
        if row["partial"]:
            chunks.append(row["partial"])
        time.sleep(0.02)
    row = m.view("alice", t)[0]
    assert len(set(chunks)) > 1 and all(
        row["history"][-1][1].startswith(c) for c in chunks
    )
    assert (
        graph.get_state({"configurable": {"thread_id": t}}).values["messages"][-1].text
        == row["history"][-1][1]
    )
    assert not m.store.get("alice", t)["history"]


def test_parallel():
    g = StateGraph(MessagesState)

    def ask(state):
        answer = interrupt(["question"])
        return {"messages": [("assistant", str(answer))]}

    for n in ["one", "two"]:
        g.add_node(n, ask).add_edge(START, n)
    m = Manager(g.compile(checkpointer=InMemorySaver()))
    t = m.store.create("alice")
    row, waiting, _ = run(m, t, prompt="test")
    assert len(waiting) == 2
    with pytest.raises(ValueError):
        run(m, t, prompt="invalid")
    result, _, _ = run(m, t, answers={w.id: i for i, w in enumerate(waiting)})
    assert {msg for role, msg in result["history"][1:]} == {"0", "1"}
    with pytest.raises(ValueError):
        m.submit("alice", t, row["execution"], answers={})


def test_waiting_threads():
    m = Manager(approval.build())
    a, b = [m.store.create("alice") for _ in range(2)]
    _, questions, _ = run(m, a, prompt="1")
    run(m, b, prompt="2")
    assert (
        run(m, a, answers={questions[0].id: "Reject"})[0]["history"][-1][1]
        == "Rejected"
    )
    assert m.view("alice", b)[1]


def test_static():
    g = (
        StateGraph(MessagesState)
        .add_node("step", lambda s: {"messages": [("assistant", "done")]})
        .add_edge(START, "step")
    )
    m = Manager(g.compile(checkpointer=InMemorySaver(), interrupt_before=["step"]))
    t = m.store.create("alice")
    _r, w, p = run(m, t, prompt="hi")
    assert p and not w
    assert run(m, t)[0]["status"] == "completed"


def test_title_and_details():
    calls = []

    def title(value):
        calls.append(value)
        return "Draft"

    m = Manager(
        tools.build(),
        title_model=RunnableLambda(title),
        details=True,
        redact=lambda value: "hidden",
    )
    t = m.store.create("alice")
    row = run(m, t, prompt="private")[0]
    assert row["title"] == "Draft" and "private" not in str(row["events"])
    m.store.update("alice", t, edited=True, title="My chat")
    assert run(m, t, prompt="more")[0]["title"] == "My chat" and len(calls) == 1


def test_failed_node_retry():
    attempts = []

    def flaky(state):
        attempts.append(1)
        if len(attempts) == 1:
            raise RuntimeError("private")
        return {"messages": [("assistant", "ok")]}

    g = StateGraph(MessagesState).add_node("step", flaky).add_edge(START, "step")
    m = Manager(g.compile(checkpointer=InMemorySaver()), debug=True)
    t = m.store.create("alice")
    row, _, pending = run(m, t, prompt="hi")
    assert pending and "private" not in row["error"] and "RuntimeError" in row["error"]
    assert run(m, t)[0]["history"] == [["user", "hi"], ["assistant", "ok"]]


def test_cancel_and_rate():
    m = Manager(minimal.build(), rate=1)
    t = m.store.create("alice")
    w = m.submit("alice", t, "", prompt="cancellable")
    for _ in range(100):
        r = m.view("alice", t)[0]
        if r["partial"]:
            break
        time.sleep(0.01)
    m.cancel("alice", t, r["execution"])
    w.join(4)
    r = m.view("alice", t)[0]
    assert r["status"] == "cancelled" and r["partial"]
    with pytest.raises(ValueError, match="Too many"):
        run(m, t, prompt="more")


def test_nested_async():
    async def respond(state):
        return {"messages": [("assistant", "nested")]}

    child = (
        StateGraph(MessagesState)
        .add_node("child", respond)
        .add_edge(START, "child")
        .compile()
    )
    g = StateGraph(MessagesState).add_node("parent", child).add_edge(START, "parent")
    m = Manager(g.compile(checkpointer=InMemorySaver()))
    row = run(m, m.store.create("alice"), prompt="hello")[0]
    assert row["history"][-1][1] == "nested"
    assert {"parent", "child"} <= {e["label"] for e in row["events"]}


def test_tool_error():
    from langchain_core.tools import tool

    @tool
    def broken(value: str) -> str:
        """Raise a test error."""
        raise ValueError("sensitive")

    def call(state):
        broken.invoke("x")

    g = StateGraph(MessagesState).add_node("call", call).add_edge(START, "call")
    m = Manager(g.compile(checkpointer=InMemorySaver()))
    row = run(m, m.store.create("alice"), prompt="hello")[0]
    assert any(e["type"] == "tool" and e["status"] == "failed" for e in row["events"])
    assert "sensitive" not in str(row)


def test_regenerate_and_json(tmp_path):
    from examples.callable_chat import count

    path = tmp_path / "index.json"
    agent = RunnableLambda(count)
    m = Manager(agent, path, allow_regenerate=True)
    t = m.store.create("alice")
    row = run(m, t, prompt="hello")[0]
    assert row["events"][0]["label"] == "Counting characters"
    m = Manager(agent, path, allow_regenerate=True)
    assert run(m, t, regenerate=True)[0]["history"] == [
        ["user", "hello"],
        ["assistant", "5 characters"],
    ]
    assert not m.store.list("bob")
    m.store.delete("alice", t)
    assert not Manager(agent, path).store.list("alice")


def test_no_saver():
    g = (
        StateGraph(MessagesState)
        .add_node(
            "answer", lambda s: {"messages": [("assistant", str(len(s["messages"])))]}
        )
        .add_edge(START, "answer")
    )
    m = Manager(g.compile())
    t = m.store.create("alice")
    run(m, t, prompt="hello")
    assert run(m, t, prompt="again")[0]["history"][-1] == ["assistant", "1"]


def test_unsupported_output():
    m = Manager(RunnableLambda(lambda value: {"unknown": value}))
    row = run(m, m.store.create("alice"), prompt="test")[0]
    assert row["status"] == "failed" and "assistant message" in row["hint"]


def test_stream_failure_keeps_partial():
    async def broken(value):
        yield "partial"
        raise ValueError("private")

    m = Manager(RunnableLambda(broken))
    t = m.store.create("alice")
    row = run(m, t, prompt="hello")[0]
    assert row["status"] == "failed" and row["partial"] == "partial"
    assert not row["history"] and "private" not in str(row)
