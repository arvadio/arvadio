import sqlite3

import pytest
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, MessagesState, StateGraph

from arvadio.engine import Manager
from arvadio.migration import import_sqlite, separate_profile


def test_existing_database(tmp_path):
    conn = sqlite3.connect(tmp_path / "original.db", check_same_thread=False)
    saver = SqliteSaver(conn)
    graph = (
        StateGraph(MessagesState)
        .add_node("chat", lambda state: {"messages": [("assistant", "reply")]})
        .add_edge(START, "chat")
        .compile(checkpointer=saver)
    )
    for tid in ("old", "recent"):
        graph.invoke(
            {"messages": [("user", tid + " question")]},
            {"configurable": {"thread_id": tid}},
        )
    m = Manager(graph, tmp_path / "index.db", stream_nodes=["chat"])
    assert import_sqlite(m, "owner") == 2
    assert [r["title"] for r in m.store.summaries("owner")] == [
        "recent question",
        "old question",
    ]
    assert m.view("owner", "old")[0]["history"] == [
        ["user", "old question"],
        ["assistant", "reply"],
    ]
    assert m.store.get("owner", "old")["history"] == []
    m.submit("owner", "old", "", prompt="continue").join(5)
    assert (
        len(graph.get_state({"configurable": {"thread_id": "old"}}).values["messages"])
        == 4
    )
    assert not m.store.summaries("other")
    with pytest.raises(PermissionError):
        import_sqlite(m, "other")
    separate_profile(m.store, "other")
    tid = m.store.create("other")
    m.submit("other", tid, "", prompt="private").join(5)
    graph.invoke(
        {"messages": [("user", "external")]},
        {"configurable": {"thread_id": "external"}},
    )
    assert import_sqlite(m, "other") == 0
    assert import_sqlite(m, "owner") == 1
    assert [r["id"] for r in m.store.summaries("other")] == [tid]
    assert tid not in [r["id"] for r in m.store.summaries("owner")]
    m.store.delete("owner", "recent")
    assert import_sqlite(Manager(graph, tmp_path / "index.db"), "owner") == 0
    conn.close()


def test_node_filter(monkeypatch):
    from langchain_core.language_models.fake_chat_models import FakeListChatModel
    from langgraph.checkpoint.memory import InMemorySaver

    def plan(state):
        FakeListChatModel(responses=["internal"]).invoke(state["messages"])
        return {}

    def chat(state):
        return {
            "messages": [
                FakeListChatModel(responses=["answer"]).invoke(state["messages"])
            ]
        }

    graph = (
        StateGraph(MessagesState)
        .add_node("plan", plan)
        .add_node("chat", chat)
        .add_edge(START, "plan")
        .add_edge("plan", "chat")
        .compile(checkpointer=InMemorySaver())
    )
    manager = Manager(graph, stream_nodes=["chat"])
    tid = manager.store.create("alice")
    chunks = []
    update = manager.store.update

    def record(*args, **kw):
        if kw.get("partial"):
            chunks.append(kw["partial"])
        update(*args, **kw)

    monkeypatch.setattr(manager.store, "update", record)
    manager.submit("alice", tid, "", prompt="hi").join(5)
    assert chunks and all("answer".startswith(value) for value in chunks)
    assert manager.view("alice", tid)[0]["history"][-1] == ["assistant", "answer"]


def test_database_binding(tmp_path):
    from arvadio.migration import sync_history, validate_db

    conn = sqlite3.connect(tmp_path / "chatbot.db", check_same_thread=False)
    saver = SqliteSaver(conn)
    graph = (
        StateGraph(MessagesState)
        .add_node("chat", lambda state: {"messages": [("assistant", "hi")]})
        .add_edge(START, "chat")
        .compile(checkpointer=saver)
    )
    for db in ("auto", conn, saver):
        validate_db(graph, db)
    with pytest.raises(ValueError):
        validate_db(graph, "another.db")
    manager = Manager(graph, tmp_path / "history.db")
    assert sync_history(manager, "owner") == 0
    graph.invoke(
        {"messages": [("user", "original")]}, {"configurable": {"thread_id": "old"}}
    )
    assert sync_history(manager, "owner") == 1
    manager.store.update("owner", "old", title="Keep this title", edited=True)
    graph.invoke(
        {"messages": [("user", "newer")]}, {"configurable": {"thread_id": "new"}}
    )
    assert sync_history(manager, "owner") == 1
    assert manager.store.get("owner", "old")["title"] == "Keep this title"
    conn.close()
