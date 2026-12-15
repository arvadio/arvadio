"""Durable async graph with a dedicated resource loop."""

import asyncio
from concurrent.futures import Future
from pathlib import Path
from threading import Thread

import streamlit as st
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph import START, MessagesState, StateGraph

import claris


async def respond(state):
    await asyncio.sleep(0.1)
    return {
        "messages": [("assistant", f"Saved turn {len(state['messages']) // 2 + 1}")]
    }


class Service:
    def __init__(self, path):
        self.ready = Future()
        self.thread = Thread(target=self.run, args=(path,), daemon=True)
        self.thread.start()
        self.graph, self.loop, self.stop = self.ready.result(timeout=15)

    def run(self, path):
        try:
            asyncio.run(self.serve_graph(path))
        except Exception as exc:
            if self.ready.done():
                raise
            self.ready.set_exception(exc)

    async def serve_graph(self, path):
        async with AsyncSqliteSaver.from_conn_string(str(path)) as saver:
            graph = (
                StateGraph(MessagesState)
                .add_node("respond", respond)
                .add_edge(START, "respond")
                .compile(checkpointer=saver)
            )
            stop = asyncio.Event()
            self.ready.set_result((graph, asyncio.get_running_loop(), stop))
            await stop.wait()

    def close(self):
        self.loop.call_soon_threadsafe(self.stop.set)
        self.thread.join(timeout=10)


@st.cache_resource(on_release=Service.close)
def build():
    Path(".claris").mkdir(exist_ok=True)
    return Service(".claris/async.db")


if __name__ == "__main__":
    service = build()
    claris.serve(
        agent=service.graph,
        async_loop=service.loop,
        storage=".claris/async-index.db",
        allow_regenerate=True,
    )
