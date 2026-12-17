"""Use an isolated CI PostgreSQL database. Only child processes created here are killed."""

import multiprocessing
import os
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

import arvadio

DSN = os.getenv("ARVADIO_TEST_POSTGRES")
pytestmark = pytest.mark.skipif(
    not DSN, reason="Set ARVADIO_TEST_POSTGRES to an isolated test database"
)
HEAD = {"X-Arvadio": "1"}


def wait_until(check, seconds=30):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        value = check()
        if value:
            return value
        time.sleep(0.1)
    raise AssertionError("Timed out waiting for cluster state")


def user(tenant, subject):
    return arvadio.Principal(tenant, subject)


def demo(prompt):
    yield "start "
    if prompt == "slow":
        time.sleep(1.8)
    yield prompt


def app(version, mode="api", attempts=2, resolve=user, agent=demo):
    policy = arvadio.Production(
        lambda r: user(r.headers.get("X-Org", "test"), "dev"),
        lambda *_: True,
        version,
        resolve=resolve,
        worker_mode=mode,
        lease_seconds=3,
        max_attempts=attempts,
    )
    return arvadio.serve(agent, asgi=True, production=policy, storage=DSN)


def browser(*args, **kw):
    return TestClient(app(*args, **kw), headers=HEAD, base_url="https://test.example")


def run_worker(version, attempts):
    with browser(version, "worker", attempts):
        time.sleep(90)


@contextmanager
def child(version, attempts=2):
    process = multiprocessing.get_context("spawn").Process(
        target=run_worker, args=(version, attempts)
    )
    process.start()
    try:
        yield process
    finally:
        if process.is_alive():
            process.kill()
        process.join(10)
        assert process.exitcode is not None


def submit(c, tid, key="first", prompt="slow", execution=""):
    return c.post(
        "/api/run",
        json={"id": tid, "execution": execution, "prompt": prompt},
        headers={"Idempotency-Key": key},
    )


def state(c, tid):
    result = c.get("/api/chat", params={"id": tid})
    assert result.status_code == 200, result.text
    return result.json()


@pytest.mark.parametrize("attempts,expected", [(1, "interrupted"), (2, "completed")])
def test_kill_and_reclaim(attempts, expected):
    version = uuid4().hex
    with browser(version, attempts=attempts) as api, child(version, attempts) as worker:
        wait_until(lambda: api.get("/ready").status_code == 200)
        tid = api.post("/api/chats").json()["id"]
        first = submit(api, tid).json()
        wait_until(lambda: state(api, tid)["partial"] == "start ")
        worker.kill()
        worker.join(10)
    with browser(version, attempts=attempts) as other, child(version, attempts):
        assert submit(other, tid).json() == first
        wait_until(lambda: state(other, tid)["status"] == expected)
        row = state(other, tid)
        assert row["execution"] == first["execution"]
        if attempts == 2:
            assert row["history"] == [["user", "slow"], ["assistant", "start slow"]]
            sse = other.get("/api/events", params={"id": tid, **first}).text
            assert '"done":true' in sse and "slow" in sse
        assert len(other.get("/api/export?id=" + tid).json()["runs"]) == 1
        assert other.delete("/api/chat?id=" + tid).is_success


def test_cross_replica():
    version = uuid4().hex
    with (
        browser(version) as a,
        browser(version) as b,
        browser(version, "worker") as worker,
    ):
        wait_until(lambda: a.get("/ready").is_success)
        assert worker.get("/api/config").status_code == 404
        tid = a.post("/api/chats").json()["id"]
        assert (
            b.get("/api/chat?id=" + tid, headers={"X-Org": "other"}).status_code == 404
        )
        with ThreadPoolExecutor(2) as pool:
            left, right = pool.map(lambda c: submit(c, tid), [a, b])
        assert (
            left.status_code == right.status_code == 200 and left.json() == right.json()
        )
        assert submit(b, tid, prompt="different").status_code == 409
        wait_until(lambda: state(a, tid)["partial"] == "start ")
        assert b.post("/api/stop", json={"id": tid, **left.json()}).is_success
        wait_until(lambda: state(b, tid)["status"] == "cancelled")
        assert b.delete("/api/chat?id=" + tid).is_success


def test_expired_worker_cannot_write():
    from arvadio._postgres import LostClaim

    version = uuid4().hex
    with browser(version) as a, browser(version) as b:
        tid = a.post("/api/chats").json()["id"]
        assert submit(a, tid).is_success
        old = a.app.state.manager.store
        new = b.app.state.manager.store
        key, execution, _, token, *_ = old.claim()
        assert not new.claim()
        old.db.execute(
            "UPDATE jobs SET available=now()-interval '1 second' WHERE execution=?",
            (execution,),
        )
        replacement = new.claim()[3]
        assert old.heartbeat(*key, execution, token)
        with pytest.raises(LostClaim):
            old.update(*key, fence=token, status="completed")
        new.update(*key, fence=replacement, status="interrupted")
        assert a.delete("/api/chat?id=" + tid).is_success


def test_revoked_before_claim():
    version = uuid4().hex
    with browser(version) as c:
        tid = c.post("/api/chats").json()["id"]
        assert submit(c, tid).is_success
        with browser(version, "worker", resolve=lambda *_: None):
            wait_until(lambda: state(c, tid)["status"] == "failed")
            assert not state(c, tid)["history"]
        assert c.delete("/api/chat?id=" + tid).is_success


def test_separate_postgres_graph_connections():
    from langgraph.checkpoint.postgres import PostgresSaver
    from langgraph.graph import START, MessagesState, StateGraph

    def answer(state):
        return {
            "messages": [("assistant", "Received " + state["messages"][-1].content)]
        }

    graph = (
        StateGraph(MessagesState).add_node("answer", answer).add_edge(START, "answer")
    )
    version = uuid4().hex
    with (
        PostgresSaver.from_conn_string(DSN) as reader,
        PostgresSaver.from_conn_string(DSN) as writer,
    ):
        reader.setup()
        with (
            browser(
                version, attempts=1, agent=graph.compile(checkpointer=reader)
            ) as api,
            browser(
                version, "worker", attempts=1, agent=graph.compile(checkpointer=writer)
            ),
        ):
            tid = api.post("/api/chats").json()["id"]
            previous = ""
            expected = []
            for text in ("one", "two"):
                response = submit(api, tid, key=text, prompt=text, execution=previous)
                assert response.is_success, response.text
                previous = response.json()["execution"]
                wait_until(lambda: state(api, tid)["status"] != "running")
                expected += [["user", text], ["assistant", "Received " + text]]
                assert state(api, tid)["history"] == expected
            assert api.delete("/api/chat?id=" + tid).is_success
            reader.delete_thread(tid)


def test_readiness_and_version_routing():
    version = uuid4().hex
    with browser(version) as api, browser(uuid4().hex, "worker"):
        assert api.get("/health").is_success
        assert api.get("/ready").status_code == 503
        tid = api.post("/api/chats").json()["id"]
        assert (
            api.post(
                "/api/run", json={"id": tid, "execution": "", "prompt": "hello"}
            ).status_code
            == 422
        )
        assert submit(api, tid, prompt="hello").is_success
        with browser(version, "worker") as worker:
            wait_until(lambda: worker.get("/ready").is_success)
            assert api.get("/ready").is_success
            wait_until(lambda: state(api, tid)["status"] == "completed")
        assert api.get("/ready").status_code == 503
        assert api.delete("/api/chat?id=" + tid).is_success


def test_uncheckpointed_cleanup_has_no_per_chat_tombstone():
    service = app(uuid4().hex)
    store = service.state.manager.store
    with TestClient(service, headers=HEAD, base_url="https://test.example") as client:
        for _ in range(8):
            tid = client.post("/api/chats").json()["id"]
            assert client.delete("/api/chat", params={"id": tid}).is_success
            with store.lock, store.db:
                assert (
                    store.db.execute(
                        "SELECT 1 FROM hidden_threads WHERE id=?", (tid,)
                    ).fetchone()
                    is None
                )
