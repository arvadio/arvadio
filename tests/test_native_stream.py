"""Transport invariants independent of provider and model speed."""

import asyncio
import json
from threading import Event

import pytest
from langchain_core.messages import AIMessageChunk
from langchain_core.runnables import RunnableLambda

from arvadio._stream import LiveStream, Snapshots
from arvadio.adapters import visible
from arvadio.engine import Manager


def payload(frame):
    return json.loads(frame.split("data: ", 1)[1])


def test_live_reconnect_and_overflow():
    async def read():
        stream = LiveStream()
        stream.publish(content="α", node="answer")
        stream.publish(content="αβ")
        first = stream.read(0)
        assert payload(await anext(first)) == {"delta": "α", "node": "answer"}
        await first.aclose()
        assert not stream.subscribers
        again = stream.read(1)
        assert payload(await anext(again)) == {"delta": "β"}
        await again.aclose()
        for i in range(300):
            stream.publish(content="αβ" + "x" * (i + 1))
        stream.publish()
        frames = [payload(f) async for f in stream.read(1)]
        assert frames == [{"replace": "αβ" + "x" * 300, "resync": True, "events": []}]
        assert not stream.subscribers

    asyncio.run(read())


def test_snapshot_write_does_not_serialize_generation():
    pending = Event()
    release = Event()
    writes = []

    def write(text):
        pending.set()
        assert release.wait(4)
        writes.append(text)

    snapshots = Snapshots(write)
    snapshots.append("a")
    assert pending.wait(2)
    snapshots.append("ab")
    snapshots.append("abc")
    release.set()
    snapshots.flush()
    assert writes == ["a", "abc"]


@pytest.mark.parametrize("fail", [False, True])
def test_concurrent_generators_and_recovery(fail):
    gate = Event()

    async def tokens(prompt):
        yield prompt
        while not gate.is_set():
            await asyncio.sleep(0.001)
        yield "Ω" * 24000
        yield "final"
        if fail:
            raise ValueError("private")

    m = Manager(RunnableLambda(tokens))
    jobs = []
    streams = []
    for user in ["alice", "bob", "carol"]:
        tid = m.store.create(user)
        job = m.submit(user, tid, "", prompt=user)
        streams.append(m.streams[((user, tid), job.execution)])
        jobs.append((user, tid, job))

    async def read():
        readers = [s.read(0) for s in streams]

        async def text(reader):
            async for frame in reader:
                if "delta" in payload(frame):
                    return payload(frame)["delta"]
            raise AssertionError("Missing text")

        first = await asyncio.wait_for(asyncio.gather(*(text(r) for r in readers)), 5)
        assert first == ["alice", "bob", "carol"]
        gate.set()
        for (user, tid, job), reader in zip(jobs, readers, strict=True):
            rest = "".join([payload(f).get("delta", "") async for f in reader])
            assert rest == "Ω" * 24000 + "final"
            job.join(5)
            row = m.store.get(user, tid)
            assert row["status"] == ("failed" if fail else "completed")
            assert (row["partial"] if fail else row["history"][-1][1]) == user + rest
            durable = [
                json.loads(s).get("delta", "")
                for _, s in m.store.frames(user, tid, job.execution, 0)
            ]
            assert "".join(durable) == user + rest

    try:
        asyncio.run(asyncio.wait_for(read(), 12))
    finally:
        gate.set()
    assert not m.streams


def test_reasoning_is_not_public_text():
    chunk = AIMessageChunk(
        content=[
            {"type": "reasoning", "reasoning": "private"},
            {"type": "text", "text": "Visible."},
        ]
    )
    assert visible(chunk) == "Visible."
    assert chunk.content[0]["reasoning"] == "private"


def test_stopping_flushes_latest_durable_text():
    started = Event()
    release = Event()

    def tokens(_prompt):
        yield "First"
        yield " second"
        started.set()
        assert release.wait(5)
        yield " third"

    m = Manager(RunnableLambda(tokens))
    tid = m.store.create("local")
    job = m.submit("local", tid, "", prompt="cancel")
    assert started.wait(3)
    m.cancel("local", tid, job.execution)
    release.set()
    job.join(5)
    row = m.store.get("local", tid)
    assert row["status"] == "cancelled"
    assert row["partial"].startswith("First second")
    assert (
        "".join(
            json.loads(s).get("delta", "")
            for _, s in m.store.frames("local", tid, job.execution, 0)
        )
        == row["partial"]
    )


def test_ui_projection_preserves_provider_blocks_and_private_metadata():
    from langchain_core.messages import AIMessage

    from arvadio._ui.model import without_display_calls

    blocks = [
        {"type": "reasoning", "reasoning": "private"},
        {"type": "text", "text": "नमस्ते\n  code"},
        {"type": "tool_use", "name": "render_ui", "id": "ui", "input": {}},
    ]
    msg = AIMessage(
        content=blocks,
        additional_kwargs={"opaque": "continuation"},
        tool_calls=[{"name": "render_ui", "args": {}, "id": "ui"}],
    )
    cleaned = without_display_calls(msg)
    assert visible(cleaned) == "नमस्ते\n  code"
    assert cleaned.content == blocks[:2] and cleaned.additional_kwargs == {
        "opaque": "continuation"
    }
    assert not cleaned.tool_calls and len(msg.tool_calls) == 1


def test_async_multi_node_graph_uses_native_writer_only():
    from langchain_core.messages import AIMessage
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.graph import START, MessagesState, StateGraph

    calls = []
    release = Event()

    async def plan(state):
        calls.append("plan")
        return {"messages": [AIMessage(content="internal plan")]}

    async def writer(state):
        calls.append("writer")
        assert state["messages"][-1].content == "internal plan"
        while not release.is_set():
            await asyncio.sleep(0.001)
        return {"messages": [AIMessage(content="Final public answer.")]}

    graph = (
        StateGraph(MessagesState)
        .add_node("plan", plan)
        .add_node("writer", writer)
        .add_edge(START, "plan")
        .add_edge("plan", "writer")
        .compile(checkpointer=InMemorySaver())
    )
    m = Manager(
        graph,
        stream_nodes=["writer"],
        history_mapper=lambda state: (
            [("assistant", state["messages"][-1].content)]
            if state.get("messages")
            else []
        ),
    )
    tid = m.store.create("private")
    job = m.submit("private", tid, "", prompt="run workflow")
    live = m.streams[(("private", tid), job.execution)]
    release.set()
    job.join(8)

    async def read():
        return "".join([payload(f).get("delta", "") async for f in live.read(0)])

    assert asyncio.run(read()) == "Final public answer."
    assert calls == ["plan", "writer"]
    assert m.view("private", tid)[0]["history"] == [
        ["assistant", "Final public answer."]
    ]


def test_burst_queues_one_wakeup_and_survives_closed_reader():
    async def scenario():
        stream = LiveStream()
        dead = asyncio.new_event_loop()
        dead.close()
        stale = asyncio.Event()
        stream.subscribers[stale] = dead
        reader = stream.read(0)
        waiting = asyncio.create_task(anext(reader))
        await asyncio.sleep(0)
        for i in range(200):
            stream.publish(content="Ω" * (i + 1))
        stream.publish()
        assert stale not in stream.subscribers
        assert len(stream.scheduled) == 1
        frames = [await waiting] + [f async for f in reader]
        assert [payload(f) for f in frames] == [{"delta": "Ω"}] * 200
        assert not stream.scheduled
        assert not stream.subscribers

    asyncio.run(scenario())
