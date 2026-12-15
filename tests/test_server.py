import json
import sqlite3
import time

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, MessagesState, StateGraph

import arvadio
from examples import approval


def client(app):
    return TestClient(
        app,
        base_url="http://127.0.0.1",
        client=("127.0.0.1", 5000),
        headers={"x-arvadio": "1"},
    )


def turn(c, tid, execution="", **body):
    r = c.post("/api/run", json=dict(id=tid, execution=execution, **body))
    assert r.status_code == 200, r.text
    events = c.get("/api/events", params={"id": tid, **r.json()})
    assert events.headers["content-type"].startswith("text/event-stream")
    chunks = [
        json.loads(line[6:])
        for line in events.text.splitlines()
        if line.startswith("data: ")
    ]
    assert chunks[-1] == {"done": True}
    return c.get("/api/chat", params={"id": tid}).json(), chunks


def test_sse_and_browser_isolation():
    def answer(text):
        for part in ["## Title\n", "**Answer**\n", text]:
            yield part
            time.sleep(0.12)

    app = arvadio.create_app(answer)
    c = client(app)
    assert 'type="module"' in c.get("/").text
    assert c.get("/logo.png").status_code == 200
    tid = c.post("/api/chats").json()["id"]
    row, chunks = turn(c, tid, prompt="Hello 🌎")
    assert len(chunks) > 1 and row["history"][-1][1] == "## Title\n**Answer**\nHello 🌎"
    assert client(app).get("/api/chat", params={"id": tid}).status_code == 404
    assert (
        c.post("/api/chats", headers={"origin": "https://invalid.example"}).status_code
        == 403
    )
    assert c.patch(
        "/api/chat", params={"id": tid}, json={"title": "Saved", "pinned": True}
    ).is_success
    assert c.get("/api/chats").json()[0]["title"] == "Saved"
    assert c.delete("/api/chat", params={"id": tid}).is_success


def test_local_sqlite_resume_and_limits(tmp_path):
    conn = sqlite3.connect(tmp_path / "old.db", check_same_thread=False)
    graph = (
        StateGraph(MessagesState)
        .add_node(
            "chat",
            lambda s: {
                "messages": [
                    AIMessage(
                        content=[
                            {"type": "text", "text": "one"},
                            {"type": "output_text", "text": " two"},
                        ],
                        response_metadata={"finish_reason": "length"},
                    )
                ]
            },
        )
        .add_edge(START, "chat")
        .compile(checkpointer=SqliteSaver(conn))
    )
    tid = "old/2024 ?"
    graph.invoke(
        {"messages": [("user", "Before installation")]},
        {"configurable": {"thread_id": tid}},
    )
    app = arvadio.create_app(graph, db=conn, storage=tmp_path / "index.sqlite")
    assert (
        TestClient(app, headers={"x-arvadio": "1"}).get("/api/chats").status_code == 403
    )
    assert client(app).get("/api/chats?refresh=true").json()[0]["id"] == tid
    row, _ = turn(client(app), tid, prompt="Next")
    assert row["limited"] and row["canContinue"]
    assert len(row["history"]) == 4
    assert row["history"][-1] == ["assistant", "one two"]
    conn.close()


def test_approval_resume():
    c = client(arvadio.create_app(approval.build()))
    tid = c.post("/api/chats").json()["id"]
    row, _ = turn(c, tid, prompt="Review")
    assert row["pending"]
    row, _ = turn(c, tid, row["execution"], answers={row["waiting"][0]["id"]: "Reject"})
    assert row["history"][-1][1] == "Rejected"


def test_error_id_and_safe_debug_message(caplog):
    def fail(prompt):
        raise TimeoutError("private provider body")

    c = client(arvadio.create_app(fail, debug=True))
    tid = c.post("/api/chats").json()["id"]
    row, _ = turn(c, tid, prompt="check")
    assert row["status"] == "failed" and row["error_code"] == "NET01"
    assert row["execution"][:10] in caplog.text
    assert "TimeoutError" in row["error"] and "test_server.py" in row["error"]
    assert "private provider body" not in caplog.text + str(row)


def test_request_validation_does_not_echo_inputs():
    response = client(arvadio.create_app(str)).post(
        "/api/run", json={"id": {"internal": "sample-private"}}
    )
    assert response.status_code == 422
    assert "sample-private" not in response.text


def test_progress_reaches_sse_before_completion():
    from langgraph.config import get_stream_writer

    def step(state):
        get_stream_writer()({"type": "status", "message": "Checking delivery"})
        time.sleep(0.35)
        return {"messages": [("assistant", "Ready")]}

    graph = (
        StateGraph(MessagesState)
        .add_node("step", step)
        .add_edge(START, "step")
        .compile()
    )
    c = client(arvadio.create_app(graph))
    tid = c.post("/api/chats").json()["id"]
    row, chunks = turn(c, tid, prompt="test")
    assert any(
        event["label"] == "Checking delivery"
        for chunk in chunks
        for event in chunk.get("events", [])
    )
    assert row["status"] == "completed"
