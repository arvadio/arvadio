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
    trace = c.get("/api/trace", params={"id": tid}).json()
    assert trace["diagnostics"][0]["code"] == "NET01"
    assert "private provider body" not in str(trace)


def test_request_validation_does_not_echo_inputs():
    response = client(arvadio.create_app(str)).post(
        "/api/run", json={"id": {"internal": "sample-private"}}
    )
    assert response.status_code == 422
    assert "sample-private" not in response.text
    assert response.json()["code"] == "INPUT01"
    assert {"field": "execution", "reason": "required"} in response.json()["issues"]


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


def test_pdf_and_text_turns():
    import base64

    def mapper(question, files):
        assert files[0].name == "policy.pdf"
        assert files[0].open().read() == b"%PDF-1.7"
        return question + files[1].data.decode()

    c = client(arvadio.create_app(lambda x: x, file_mapper=mapper))
    tid = c.post("/api/chats").json()["id"]
    files = [
        {"name": "../policy.pdf", "data": base64.b64encode(b"%PDF-1.7").decode()},
        {"name": "notes.txt", "data": "eWVz"},
    ]
    row, _ = turn(c, tid, prompt="Return? ", files=files)
    assert row["history"] == [["user", "Return? "], ["assistant", "Return? yes"]]
    row, _ = turn(c, tid, row["execution"], prompt="Plain")
    assert row["history"][-1][1] == "Plain"
    for bad in [
        files * 3,
        [{"name": "a.pdf", "data": "eWVz"}],
        [{"name": "a.txt", "data": "!invalid"}],
    ]:
        assert (
            c.post(
                "/api/run",
                json={
                    "id": tid,
                    "execution": row["execution"],
                    "prompt": "Read",
                    "files": bad,
                },
            ).status_code
            == 422
        )


def test_graph_upload():
    from langchain_core.messages import HumanMessage

    graph = StateGraph(MessagesState)
    graph.add_node(
        "reply",
        lambda state: {"messages": [AIMessage(content=state["messages"][-1].content)]},
    )
    graph.add_edge(START, "reply")
    c = client(
        arvadio.create_app(
            graph.compile(),
            file_mapper=lambda q, files: {
                "messages": [HumanMessage(content=q + files[0].name)]
            },
        )
    )
    tid = c.post("/api/chats").json()["id"]
    row, _ = turn(
        c, tid, prompt="Read ", files=[{"name": "policy.txt", "data": "eWVz"}]
    )
    assert row["history"][-1][1] == "Read policy.txt"


def test_shared_api_and_tunnel_origin():
    from arvadio.sharing import LinkAccess, Links

    links = Links()
    links.tunnel = "https://example.trycloudflare.com"
    app = LinkAccess(arvadio.create_app(str), links)
    with TestClient(
        app,
        base_url="http://example.trycloudflare.com",
        client=("127.0.0.1", 4000),
        headers={"origin": links.tunnel, "x-arvadio": "1"},
    ) as c:
        assert c.get("/api/config").status_code == 403
        c.headers["x-arvadio-share"] = links.secret
        r = c.get("/api/config")
        assert r.status_code == 200 and "Secure" in r.headers["set-cookie"]
    assert client(app).get("/api/config").status_code == 200
    remote = TestClient(
        app,
        base_url="http://127.0.0.1",
        client=("192.168.1.7", 4010),
        headers={"x-arvadio": "1"},
    )
    assert remote.get("/api/config").status_code == 403


def test_upstream_outage_and_checkpoint_resume():
    """Exercise real loopback HTTP failures without sending prompts to a provider."""
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from threading import Thread

    import httpx
    from langgraph.checkpoint.memory import InMemorySaver

    failures = [429, 503, 200]

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(failures.pop(0))
            self.end_headers()
            self.wfile.write(b"restored")

    with HTTPServer(("127.0.0.1", 0), Handler, bind_and_activate=False) as upstream:
        upstream.server_bind()

        def answer(state):
            with httpx.Client(timeout=3, trust_env=False) as http:
                response = http.get(f"http://127.0.0.1:{upstream.server_port}/")
                return {
                    "messages": [AIMessage(content=response.raise_for_status().text)]
                }

        graph = (
            StateGraph(MessagesState)
            .add_node("answer", answer)
            .add_edge(START, "answer")
        )
        with client(
            arvadio.create_app(graph.compile(checkpointer=InMemorySaver()))
        ) as c:
            tid = c.post("/api/chats").json()["id"]
            row, _ = turn(c, tid, prompt="Status?")
            assert row["status"] == "failed" and row["pending"]
            upstream.server_activate()
            thread = Thread(target=upstream.serve_forever, daemon=True)
            thread.start()
            try:
                for _ in range(2):
                    row, _ = turn(c, tid, row["execution"])
                    assert row["status"] == "failed" and row["pending"]
                row, _ = turn(c, tid, row["execution"])
                assert row["status"] == "completed"
                assert row["history"] == [
                    ["user", "Status?"],
                    ["assistant", "restored"],
                ]
                assert not failures
            finally:
                upstream.shutdown()
                thread.join(5)


def test_display_validation_is_private_and_side_effect_free():
    called = []

    def agent(value):
        called.append(value)
        return "OK"

    for debug in (False, True):
        app = arvadio.create_app(agent, debug=debug, generative_ui="full")
        with client(app) as c:
            tid = c.post("/api/chats").json()["id"]
            path = "/api/validate-display?id=" + tid
            data = {
                "type": "chart",
                "schema_version": "1.0",
                "id": "daily",
                "props": {
                    "xKey": "day",
                    "yKey": "units",
                    "data": [{"day": "Mon", "units": 4}],
                },
            }
            checked = c.post(path, json=data)
            if not debug:
                assert checked.status_code == 403
                continue
            assert checked.json() == {"valid": True, "nodes": 1}
            data["props"]["data"][0]["units"] = "private-note"
            failed = c.post(path, json=data)
            assert failed.status_code == 422
            assert "data[0]" in failed.text and "private-note" not in failed.text
            assert (
                c.post(
                    path,
                    json={
                        "schema_version": "1.0",
                        "id": "preview",
                        "type": "custom_app",
                        "props": {"label": "Sample", "html": "<p>OK</p>"},
                    },
                ).status_code
                == 422
            )
            assert c.get("/api/chat", params={"id": tid}).json()["history"] == []
    assert not called


def test_news_graph_parity(tmp_path):
    compare_news(tmp_path)


def compare_news(tmp_path, generate=None):
    """Same ChatGroq client, isolated SQLite stores, no outbound requests."""
    import httpx
    from langchain_core.messages import HumanMessage
    from langchain_groq import ChatGroq
    from langgraph.graph import END

    question = "give me latest news of india today"
    fixture = [
        "I'm sorry, ",
        "but I don't have access to real-time news updates. ",
        "However, I can help you find reliable news sources.\n\n",
        "Would you like that?",
    ]
    requests = []
    inputs = []
    outputs = []

    def respond(request):
        body = json.loads(request.content)
        requests.append(body)
        assert body["stream"] is True
        events = []
        pieces = list(generate(body["messages"])) if generate else fixture
        for i, text in enumerate(pieces):
            delta = {"content": text}
            if i == 0:
                delta["role"] = "assistant"
            events.append(
                "data: "
                + json.dumps(
                    {
                        "id": "chatcmpl-test",
                        "object": "chat.completion.chunk",
                        "model": body["model"],
                        "created": 1,
                        "choices": [
                            {
                                "index": 0,
                                "delta": delta,
                                "finish_reason": "stop"
                                if i == len(pieces) - 1
                                else None,
                            }
                        ],
                    }
                )
                + "\n\n"
            )
        return httpx.Response(
            200,
            text="".join(events) + "data: [DONE]\n\n",
            headers={"Content-Type": "text/event-stream"},
        )

    def node(state):
        inputs.append([(m.type, m.content) for m in state["messages"]])
        response = model.invoke(state["messages"])
        outputs.append(response.content)
        return {"messages": [response]}

    builder = (
        StateGraph(MessagesState)
        .add_node("chat", node)
        .add_edge(START, "chat")
        .add_edge("chat", END)
    )
    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        model = ChatGroq(
            model="openai/gpt-oss-20b", api_key="offline", http_client=http
        )
        for existing in (False, True):
            connections = [
                sqlite3.connect(
                    tmp_path / f"{existing}-{i}.db", check_same_thread=False
                )
                for i in range(2)
            ]
            native, served = [
                builder.compile(checkpointer=SqliteSaver(c)) for c in connections
            ]
            config = {"configurable": {"thread_id": "1"}}
            if existing:
                native.update_state(
                    config,
                    {"messages": [("user", "Hello"), ("assistant", "Hi!")]},
                    as_node="chat",
                )
                connections[0].backup(connections[1])
            server = arvadio.create_app(
                served,
                db=connections[1],
                threads=True,
                stream=True,
                storage=tmp_path / f"index-{existing}.db",
            )
            assert server.state.manager.registry.mode == "off"
            with client(server) as c:
                if existing:
                    tid = c.get("/api/chats?refresh=true").json()[0]["id"]
                    assert tid == "1"
                else:
                    tid = c.post("/api/chats").json()["id"]
                    config = {"configurable": {"thread_id": tid}}
                native_text = "".join(
                    chunk.content
                    for chunk, _ in native.stream(
                        {"messages": [HumanMessage(content=question)]},
                        config=config,
                        stream_mode="messages",
                    )
                )
                row, chunks = turn(c, tid, prompt=question)
                expected = ([("human", "Hello"), ("ai", "Hi!")] if existing else []) + [
                    ("human", question)
                ]
                assert inputs[-2:] == [expected, expected]
                assert requests[-1] == requests[-2]
                assert "tools" not in requests[-1]
                assert requests[-1]["messages"] == [
                    {
                        "role": "user" if role == "human" else "assistant",
                        "content": content,
                    }
                    for role, content in expected
                ]
                assert outputs[-2:] == [native_text] * 2
                assert row["history"][-1][1] == native_text
                if not generate:
                    assert native_text == "".join(fixture)
                assert (
                    "".join(event.get("delta", "") for event in chunks) == native_text
                )
                for graph in [native, served]:
                    assert [
                        (m.type, m.content)
                        for m in graph.get_state(config).values["messages"]
                    ] == expected + [("ai", native_text)]
            for connection in connections:
                connection.close()
    assert len(requests) == len(inputs) == len(outputs) == 4
    return list(zip(requests, outputs, strict=True))


def test_stream_inspection_excludes_private_content():
    def answer(prompt):
        yield "private"
        yield ""
        yield " Ω"

    c = client(arvadio.create_app(answer, debug=True, stream=True))
    tid = c.post("/api/chats").json()["id"]
    row, _ = turn(c, tid, prompt="secret request")
    assert row["history"][-1] == ["assistant", "private Ω"]
    records = c.get("/api/trace", params={"id": tid}).json()["diagnostics"]
    (item,) = [r for r in records if r["code"] == "STREAM"]
    assert "2 visible chunks · 9 characters" in item["detail"]
    assert "First text" in item["detail"] and "Longest gap" in item["detail"]
    assert "secret request" not in str(item) and "private" not in str(item)
