"""Verify real HTTP delivery before generation and storage finish. No provider account."""

import json
import shutil
import socket
import sqlite3
import sys
import tempfile
import threading
import time
from pathlib import Path

import uvicorn
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessageChunk
from langchain_core.outputs import ChatGenerationChunk
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, MessagesState, StateGraph
from playwright.sync_api import sync_playwright

import arvadio

now = time.perf_counter
request = "give me latest news of india today"
parts = [
    "I cannot check live news.",
    " I can help you compare sources.",
    " Try a local newspaper",
    " or broadcaster.",
    " ✓",
]
release = threading.Event()
first_seen = threading.Event()
write_started = threading.Event()
timeline = []
gated = "--measure" not in sys.argv


class Model(BaseChatModel):
    @property
    def _llm_type(self):
        return "timed-fixture"

    def _generate(self, *args, **kwargs):
        raise AssertionError("LangGraph should request streaming")

    def _stream(self, messages, stop=None, run_manager=None, **kwargs):
        assert len(messages) == 1 and messages[0].content == request
        stamps = []
        timeline.append(stamps)
        for i, text in enumerate(parts):
            if i == 2 and len(timeline) > 1:
                assert release.wait(20)
            if i == 1:
                if len(timeline) > 1:
                    assert first_seen.wait(20)
                time.sleep(0.08)
            stamps.append(now())
            yield ChatGenerationChunk(message=AIMessageChunk(content=text))


def run(root):
    conn = sqlite3.connect(root / "chat.db", check_same_thread=False)
    model = Model()

    def chat(state):
        return {"messages": [model.invoke(state["messages"])]}

    graph = (
        StateGraph(MessagesState)
        .add_node("chat", chat)
        .add_edge(START, "chat")
        .compile(checkpointer=SqliteSaver(conn))
    )
    start = now()
    native = [
        (now(), chunk.content)
        for chunk, _ in graph.stream(
            {"messages": [("user", request)]},
            config={"configurable": {"thread_id": "1"}},
            stream_mode="messages",
        )
        if chunk.content
    ]
    native_duration = 1000 * (now() - start)
    assert [s for _, s in native] == parts
    if not gated:
        release.set()
        first_seen.set()
    app = arvadio.create_app(
        graph, db=conn, storage=root / "meta.db", stream=True, threads=True
    )
    store = app.state.manager.store
    original = store.update

    def slow(*args, **changes):
        if changes.get("partial") and not write_started.is_set():
            write_started.set()
            assert release.wait(20)
        return original(*args, **changes)

    store.update = slow
    with socket.socket() as sock, sync_playwright() as pw:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
        worker = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        worker.start()
        try:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
            page = browser.new_page()
            page.set_default_timeout(12000)
            page.goto(f"http://127.0.0.1:{sock.getsockname()[1]}")
            page.get_by_role("button", name="New chat", exact=True).click()
            box = page.get_by_role("textbox", name="Message")
            box.fill(request)
            page.evaluate("""() => {
                window.stamps = []
                const observe = () => {
                    const text = [...document.querySelectorAll('.reply .prose')].at(-1)?.innerText
                    if (text && text !== stamps.at(-1)?.text) stamps.push({text,at:performance.now()})
                }
                new MutationObserver(observe).observe(document.body,{subtree:true,childList:true,characterData:true})
                window.sent=performance.now()
            }""")
            sent = now()
            box.press("Enter")
            if gated:
                page.get_by_text(parts[0], exact=True).wait_for()
                assert len(timeline[1]) == 1
                first_seen.set()
                page.get_by_text(
                    "I can help you compare sources.", exact=False
                ).wait_for()
                assert write_started.is_set() and len(timeline[1]) == 2
                release.set()
            page.get_by_text("".join(parts), exact=True).wait_for()
            page.get_by_role("button", name="Stop generating").wait_for(state="hidden")
            complete = now()
            paints = page.evaluate("stamps.map(x=>[x.at-sent,x.text])")
            assert (
                paints
                and (not gated or paints[0][1] == parts[0])
                and paints[-1][1] == "".join(parts)
            )
            assert all("".join(parts).startswith(text) for _, text in paints)
            page.reload()
            page.get_by_text("".join(parts), exact=True).wait_for()
            assert len(timeline) == 2
            print(
                json.dumps(
                    {
                        "native_ms": [1000 * (t - start) for t, _ in native],
                        "served_model_ms": [1000 * (t - sent) for t in timeline[1]],
                        "browser_dom_ms": [t for t, _ in paints],
                        "complete_ms": 1000 * (complete - sent),
                        "native_total_ms": native_duration,
                        "blocked_write_test": gated,
                    }
                )
            )
        finally:
            first_seen.set()
            release.set()
            server.should_exit = True
            worker.join(10)
            conn.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        run(Path(folder))
