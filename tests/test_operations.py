import sqlite3
import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.types import interrupt

import arvadio
from arvadio.engine import Manager
from arvadio.sharing import LinkAccess, Links


def identity(request):
    return request.scope.get("test_principal")


def permit(user, operation):
    return operation != "approve" or "reviewer" in user.roles


def service(path, agent, **kwargs):
    policy = arvadio.Production(identity, permit, kwargs.pop("version", "g1"), **kwargs)
    return arvadio.create_app(agent, production=policy, storage=path)


def browser(app, tenant="north", subject="alex", roles=()):
    async def host(scope, receive, send):
        if subject:
            scope["test_principal"] = arvadio.Principal(
                tenant, subject, frozenset(roles)
            )
        await app(scope, receive, send)

    return TestClient(
        host,
        base_url="https://company.example",
        headers={"X-Arvadio": "1", "Origin": "https://company.example"},
    )


def wait(c, tid):
    for _ in range(400):
        row = c.get("/api/chat", params={"id": tid}).json()
        if row["status"] != "running":
            return row
        time.sleep(0.02)
    pytest.fail("No terminal result")


def test_profile_and_mount(tmp_path):
    p = arvadio.Production(identity, permit, "v1")
    for cfg in [
        {},
        {"storage": ":memory:"},
        {"storage": tmp_path / "data", "debug": True},
        {"storage": tmp_path / "uploads", "file_mapper": str},
    ]:
        with pytest.raises(ValueError):
            arvadio.create_app(str, production=p, **cfg)
    app = FastAPI()
    app.mount("/service", service(tmp_path / "index", lambda text: text))
    c = browser(app)
    assert c.get("/service/").status_code == 200
    assert c.get("/service/api/config").status_code == 200
    assert c.get("/service/api/openapi.json").json()["info"]["version"] == "1.0.0"
    assert browser(app, subject=None).get("/service/api/chats").status_code == 401
    assert "frame-ancestors" in c.get("/service/").headers["content-security-policy"]
    assert c.get("/service/ready").status_code == 200


def test_scoped_history_idempotency_and_restore(tmp_path):
    records = []

    def reply(text):
        return arvadio.current_principal().tenant + text

    app = service(tmp_path / "meta", reply, observe=records.append)
    c = browser(app)
    tid = c.post("/api/chats").json()["id"]
    body = {"id": tid, "execution": "", "prompt": " hello"}
    headers = {"Idempotency-Key": "hello"}
    first = c.post("/api/run", json=body, headers=headers)
    assert first.status_code == 200, first.text
    assert wait(c, tid)["history"][-1][1] == "north hello"
    assert first.json() == c.post("/api/run", json=body, headers=headers).json()
    assert (
        c.post(
            "/api/run", json={**body, "prompt": "another"}, headers=headers
        ).status_code
        == 409
    )
    assert len(records) == 1
    for outsider in [browser(app, "south"), browser(app, subject="sam")]:
        assert outsider.get("/api/chats").json() == []
        for op in ["chat", "export", "events"]:
            assert (
                outsider.get(
                    "/api/" + op, params={"id": tid, **first.json()}
                ).status_code
                == 404
            )
        assert (
            outsider.patch(
                "/api/chat", params={"id": tid}, json={"title": "test"}
            ).status_code
            == 404
        )
        assert outsider.delete("/api/chat", params={"id": tid}).status_code == 404
        for op in ["run", "stop"]:
            assert outsider.post("/api/" + op, json=body).status_code == 404
    with sqlite3.connect(tmp_path / "restored") as backup:
        app.state.manager.store.db.backup(backup)
    restored = browser(service(tmp_path / "restored", reply))
    result = restored.get("/api/export", params={"id": tid}).json()
    assert len(result["runs"]) == 1 and result["messages"][-1][1] == "north hello"


def test_remote_cancel_and_replay(tmp_path):
    def slow(prompt):
        for _ in range(100):
            yield "a"
            time.sleep(0.03)

    path = tmp_path / "meta"
    c = browser(service(path, slow))
    other = browser(service(path, slow))
    tid = c.post("/api/chats").json()["id"]
    payload = {"id": tid, "execution": "", "prompt": "start"}
    execution = c.post("/api/run", json=payload).json()["execution"]
    time.sleep(0.25)
    payload["execution"] = execution
    assert other.post("/api/run", json=payload).status_code == 409
    assert other.post("/api/stop", json=payload).status_code == 200
    assert wait(c, tid)["status"] == "cancelled"
    params = {"id": tid, "execution": execution}
    stream = other.get(
        "/api/events", params=params, headers={"last-event-id": "1"}
    ).text
    assert "id: 2\n" in stream and "id: 1\n" not in stream and '"done":true' in stream


def test_deadline_and_drain(tmp_path):
    def slow(_):
        time.sleep(1.6)
        return "done"

    app = service(tmp_path / "data", slow, timeout_seconds=1)
    c = browser(app)
    tid = c.post("/api/chats").json()["id"]
    c.post("/api/run", json={"id": tid, "execution": "", "prompt": "x"})
    assert wait(c, tid)["status"] == "timed_out"
    app.state.manager.draining = True
    assert c.get("/ready").status_code == 503


def test_approval_identity_and_expiration(tmp_path):
    def step(state):
        return {"messages": [("assistant", interrupt({"question": "Proceed?"}))]}

    db = sqlite3.connect(tmp_path / "graph", check_same_thread=False)
    graph = (
        StateGraph(MessagesState)
        .add_node("step", step)
        .add_edge(START, "step")
        .compile(checkpointer=SqliteSaver(db))
    )
    app = service(tmp_path / "meta", graph, approval_seconds=1)
    c = browser(app)
    reviewer = browser(app, roles=["reviewer"])
    tid = c.post("/api/chats").json()["id"]
    c.post("/api/run", json={"id": tid, "execution": "", "prompt": "x"})
    row = wait(c, tid)
    body = {
        "id": tid,
        "execution": row["execution"],
        "answers": {row["waiting"][0]["id"]: "yes"},
    }
    assert c.post("/api/run", json=body).status_code == 403
    time.sleep(1.1)
    assert reviewer.post("/api/run", json=body).status_code == 409
    db.close()


def test_expired_link():
    links = Links()
    links.close()
    c = TestClient(
        LinkAccess(arvadio.create_app(str), links),
        headers={"x-arvadio-share": links.secret, "x-arvadio": "1"},
    )
    assert c.get("/api/config").status_code == 403


def test_recovery(tmp_path):
    path = tmp_path / "meta"
    original = Manager(str, path)
    tid = original.store.create("a")
    original.store.update("a", tid, status="running", execution="lost")
    recovered = Manager(str, path)
    recovered.reconcile()
    assert recovered.store.get("a", tid)["status"] == "interrupted"


def test_sse_resync(tmp_path):
    app = service(tmp_path / "journal", str)
    c = browser(app)
    tid = c.post("/api/chats").json()["id"]
    owner = arvadio.Principal("north", "alex").owner
    store = app.state.manager.store
    store.update(owner, tid, execution="r", status="running")
    for i in range(135):
        store.update(owner, tid, partial="a" * (i + 1))
    store.update(owner, tid, status="cancelled")
    stream = c.get(
        "/api/events",
        params={"id": tid, "execution": "r"},
        headers={"Last-Event-ID": "1"},
    )
    assert '"resync": true' in stream.text and "id: 135" in stream.text
    assert len(store.frames(owner, tid, "r", 0)) == 16


def test_production_files_and_tool_policy(tmp_path):
    from langchain_core.tools import tool

    calls = []

    @tool
    def check(text: str) -> str:
        """Check the provided text."""
        calls.append(text)
        return text

    def restricted(user, operation):
        return not operation.startswith("tool:")

    p = arvadio.Production(identity, restricted, "v1", scan=lambda user, doc: False)
    app = arvadio.create_app(
        check, production=p, storage=tmp_path / "db", file_mapper=lambda q, files: q
    )
    c = browser(app)
    tid = c.post("/api/chats").json()["id"]
    body = {"id": tid, "execution": "", "prompt": "hello"}
    assert (
        c.post(
            "/api/run", json={**body, "files": [{"name": "demo.txt", "data": "eWVz"}]}
        ).status_code
        == 422
    )
    assert c.post("/api/run", json=body).status_code == 200
    assert wait(c, tid)["status"] == "failed" and not calls


def test_oidc_claim_mapping(monkeypatch):
    from types import SimpleNamespace

    import jwt
    from cryptography.hazmat.primitives.asymmetric import rsa
    from starlette.requests import Request

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    monkeypatch.setattr(
        jwt.PyJWKClient,
        "get_signing_key_from_jwt",
        lambda self, token: SimpleNamespace(key=key.public_key()),
    )
    issuer = "https://identity.example"
    authenticate = arvadio.oidc_identity(issuer, "service", issuer + "/keys")
    now = int(time.time())
    token = jwt.encode(
        {
            "sub": "alex",
            "iss": issuer,
            "aud": "service",
            "iat": now,
            "exp": now + 300,
            "tenant_id": "demo",
            "roles": ["support"],
        },
        key,
        algorithm="RS256",
    )
    request = Request(
        {"type": "http", "headers": [(b"authorization", ("Bearer " + token).encode())]}
    )
    assert authenticate(request) == arvadio.Principal(
        "demo", "alex", frozenset({"support"})
    )


def test_capacity_and_reconciliation(tmp_path):
    from threading import Event

    release = Event()

    def hold(text):
        release.wait(5)
        return text

    app = service(tmp_path / "meta", hold, tenant_limit=1)
    c = browser(app)
    other = browser(app, subject="sam")

    def submit(client):
        tid = client.post("/api/chats").json()["id"]
        return tid, client.post(
            "/api/run", json={"id": tid, "execution": "", "prompt": "test"}
        )

    tid, reply = submit(c)
    try:
        assert reply.status_code == 200
        assert submit(other)[1].status_code == 429
    finally:
        release.set()
    assert wait(c, tid)["status"] == "completed"


def _run_worker(path, tid, ready):
    from langchain_core.runnables import RunnableLambda

    def generate(prompt):
        ready.set()
        for _ in range(400):
            time.sleep(0.05)
            yield "part"

    m = Manager(RunnableLambda(generate), path)
    worker = m.submit("owner", tid, "", prompt="hello")
    worker.join(30)


@pytest.mark.parametrize("crash", [False, True])
def test_process_recovery_and_stop(tmp_path, crash):
    import multiprocessing

    ctx = multiprocessing.get_context("spawn")
    path = tmp_path / "meta"
    m = Manager(str, path)
    tid = m.store.create("owner")
    ready = ctx.Event()
    child = ctx.Process(target=_run_worker, args=(path, tid, ready))
    child.start()
    try:
        assert ready.wait(15)
        row = m.view("owner", tid)[0]
        assert row["remote"]
        if crash:
            child.terminate()
        else:
            m.cancel("owner", tid, row["execution"])
        child.join(10)
        assert not child.is_alive()
        m.reconcile()
        assert m.store.get("owner", tid)["status"] == (
            "interrupted" if crash else "cancelled"
        )
    finally:
        if child.is_alive():
            child.terminate()
            child.join()


def test_usage_export_and_deletion(tmp_path):
    app = service(tmp_path / "usage", lambda text: "Resolved")
    c = browser(app)
    tid = c.post("/api/chats").json()["id"]
    body = {"id": tid, "execution": "", "prompt": "demo"}
    run = c.post("/api/run", json=body).json()["execution"]
    assert wait(c, tid)["status"] == "completed"
    usage = c.get("/api/usage").json()["runs"]
    assert usage[0]["execution"] == run and usage[0]["reported"] == 0
    assert browser(app, tenant="west").get("/api/usage").json()["runs"] == []
    assert c.delete("/api/chat", params={"id": tid}).status_code == 200
    assert c.get("/api/usage").json()["runs"] == []
    assert app.state.manager.store.db.execute(
        "SELECT count(*) FROM arv_usage"
    ).fetchone() == (0,)


def test_plain_sqlite_history_does_not_retain_deleted_ids(tmp_path):
    manager = Manager(str, tmp_path / "plain.db")
    for _ in range(20):
        tid = manager.store.create("local")
        manager.store.delete("local", tid)
    assert (
        manager.store.db.execute("SELECT COUNT(*) FROM hidden_threads").fetchone()[0]
        == 0
    )


def test_live_cursor_reconnect_and_remote_completion(tmp_path):
    """A live client can switch replicas without concatenating the prefix twice."""
    import json
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    paused = Event()
    release = Event()

    def tokens(_):
        yield "North"
        paused.set()
        assert release.wait(12)
        yield " → South"

    path = tmp_path / "metadata.db"
    app = service(path, tokens)
    local = browser(app)
    remote = browser(service(path, tokens))
    tid = local.post("/api/chats").json()["id"]
    execution = local.post(
        "/api/run", json={"execution": "", "id": tid, "prompt": "route"}
    ).json()["execution"]
    assert paused.wait(5)
    params = {"id": tid, "execution": execution}
    feed = app.state.manager.streams[
        ((arvadio.Principal("north", "alex").owner, tid), execution)
    ]

    def reconnect(c, token):
        response = c.get("/api/events", params=params, headers={"Last-Event-ID": token})
        assert response.status_code == 200
        frames = [
            json.loads(line[6:])
            for line in response.text.splitlines()
            if line.startswith("data: ")
        ]
        assert frames[-1] == {"done": True}
        text = "North"
        for frame in frames:
            text = frame.get("replace", text + frame.get("delta", ""))
        assert text == "North → South"
        return frames

    with ThreadPoolExecutor(max_workers=1) as pool:
        try:
            cursor = f"live-{feed.sequence}"
            assert (
                browser(app, "south")
                .get("/api/events", params=params, headers={"Last-Event-ID": cursor})
                .status_code
                == 404
            )
            reading = pool.submit(reconnect, local, cursor)
            for _ in range(200):
                if feed.subscribers:
                    break
                time.sleep(0.01)
            assert feed.subscribers
        finally:
            release.set()
        assert any(
            frame.get("delta") == " → South" for frame in reading.result(timeout=6)
        )
        assert reconnect(remote, cursor)[0] == {"replace": ""}
