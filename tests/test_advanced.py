from threading import Event

import pytest
from langchain_core.runnables import RunnableLambda

from claris.engine import Manager, SubmissionError
from examples import custom_state, minimal
from examples.async_sqlite import Service


def turn(manager, tid, **options):
    execution = manager.store.get("test", tid)["execution"]
    worker = manager.submit("test", tid, execution, **options)
    worker.join(10)
    assert not worker.is_alive()
    row = manager.view("test", tid)[0]
    assert row["status"] == "completed"
    return row


def test_async_restart_and_fork(tmp_path):
    for index in range(2):
        service = Service(tmp_path / "graph.db")
        try:
            manager = Manager(
                service.graph,
                tmp_path / "index.db",
                async_loop=service.loop,
                allow_regenerate=True,
            )
            if index == 0:
                tid = manager.store.create("test")
                turn(manager, tid, prompt="one")
            else:
                row = turn(manager, tid, prompt="two")
                assert row["history"][-1] == ["assistant", "Saved turn 2"]
                assert turn(manager, tid, regenerate=True)["history"] == row["history"]
        finally:
            service.close()
        assert not service.thread.is_alive()


def test_graph_fork():
    m = Manager(minimal.build(), allow_regenerate=True)
    t = m.store.create("test")
    first = turn(m, t, prompt="one")
    before = m.state(t).config
    assert first["replay"]
    assert turn(m, t, regenerate=True)["history"] == first["history"]
    assert m.state(t).config != before
    assert m.snapshot(before).values["messages"][-1].text == first["history"][-1][1]


def test_business_state():
    m = Manager(
        custom_state.build(),
        input_mapper=custom_state.to_state,
        history_mapper=custom_state.history,
    )
    t = m.store.create("test")
    turn(m, t, prompt="my invoice")
    assert turn(m, t, prompt="help")["history"] == [
        ["user", "my invoice"],
        ["assistant", "Billing"],
        ["user", "help"],
        ["assistant", "Support"],
    ]


def test_shared_index_and_worker_limits(tmp_path):
    gate = Event()

    def wait(prompt):
        gate.wait(5)
        return prompt

    agent = RunnableLambda(wait)
    a, b = [Manager(agent, tmp_path / "shared.db", max_workers=1) for _ in range(2)]
    tid = a.store.create("test")
    worker = a.submit("test", tid, "", prompt="start")
    try:
        assert b.view("test", tid)[0]["remote"]
        with pytest.raises(SubmissionError, match="Another worker"):
            b.submit("test", tid, "", prompt="duplicate")
        with pytest.raises(SubmissionError, match="busy"):
            a.submit("other", a.store.create("other"), "", prompt="later")
    finally:
        gate.set()
        worker.join(5)
    assert b.view("test", tid)[0]["history"] == [
        ["user", "start"],
        ["assistant", "start"],
    ]


def test_sidebar_projection(tmp_path):
    m = Manager(RunnableLambda(str), tmp_path / "index.db")
    for i in range(120):
        tid = m.store.create("test")
        m.store.update("test", tid, title=str(i), partial="private")
    rows = m.store.summaries("test")
    assert len(rows) == 120 and rows[0]["title"] == "119"
    assert all(set(row) == {"title", "id", "status"} for row in rows)


def test_worker_in_another_process(tmp_path):
    import subprocess
    import sys

    path = tmp_path / "shared.db"
    manager = Manager(RunnableLambda(str), path)
    tid = manager.store.create("test")
    code = """
import sys
from langchain_core.runnables import RunnableLambda
from claris.engine import Manager
manager=Manager(RunnableLambda(str),sys.argv[1])
with manager.store.lease(sys.argv[2]):
    print('held',flush=True)
    sys.stdin.readline()
"""
    with subprocess.Popen(
        [sys.executable, "-c", code, str(path), tid],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as proc:
        try:
            assert proc.stdout.readline().strip() == "held"
            with pytest.raises(SubmissionError, match="Another worker"):
                manager.submit("test", tid, "", prompt="duplicate")
        finally:
            proc.communicate(input="done\n", timeout=10)
    assert proc.returncode == 0
    assert turn(manager, tid, prompt="one")["history"] == [
        ["user", "one"],
        ["assistant", "one"],
    ]
