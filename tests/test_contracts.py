from typing import NamedTuple

import pytest
from langchain_core.runnables import RunnableLambda
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.runtime import Runtime
from langgraph.types import interrupt

import arvadio


def test_mappers_process_full_result_once():
    seen = []

    async def run(data):
        yield data["text"]
        yield "!"

    def display(result):
        seen.append(result)
        return result.upper()

    app = arvadio.create_app(
        RunnableLambda(run), input_mapper=lambda s: {"text": s}, output_mapper=display
    )
    m = app.state.manager
    tid = m.store.create("owner")
    m.submit("owner", tid, "", prompt="hello").join(5)
    assert seen == ["hello!"]
    assert m.view("owner", tid)[0]["history"] == [
        ["user", "hello"],
        ["assistant", "HELLO!"],
    ]


class Settings(NamedTuple):
    prefix: str


def test_context_survives_resume():
    def ask(state: MessagesState, runtime: Runtime[Settings]):
        answer = interrupt("Name?")
        return {"messages": [("assistant", runtime.context.prefix + answer)]}

    graph = (
        StateGraph(MessagesState, context_schema=Settings)
        .add_node("ask", ask)
        .add_edge(START, "ask")
        .compile(checkpointer=InMemorySaver())
    )
    m = arvadio.create_app(graph, context=Settings("Hello ")).state.manager
    tid = m.store.create("test")
    m.submit("test", tid, "", prompt="Begin").join(5)
    row, waiting, _ = m.view("test", tid)
    m.submit("test", tid, row["execution"], answers={waiting[0].id: "Ada"}).join(5)
    assert m.view("test", tid)[0]["history"][-1] == ["assistant", "Hello Ada"]
    with pytest.raises(ValueError, match="history_mapper"):
        arvadio.create_app(graph, output_mapper=str)


def test_bad_mapper_is_not_shown_to_user():
    def bad_mapper(_):
        raise RuntimeError("private content")

    m = arvadio.create_app(str, output_mapper=bad_mapper).state.manager
    tid = m.store.create("test")
    m.submit("test", tid, "", prompt="hello").join(5)
    row = m.store.get("test", tid)
    assert row["status"] == "failed" and "private content" not in str(row)
