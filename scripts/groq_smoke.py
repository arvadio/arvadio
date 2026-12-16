"""Opt-in real model smoke check. Uses a synthetic question and a temporary SQLite saver."""

import os
import sqlite3
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, MessagesState, StateGraph

import arvadio


def main():
    for name in ("arvadio", "langchain-core", "langgraph", "langchain-groq", "groq"):
        print(name, version(name))
    if not os.getenv("GROQ_API_KEY"):
        raise SystemExit("Set GROQ_API_KEY locally to run the optional live check.")
    from langchain_groq import ChatGroq

    model = arvadio.ui(ChatGroq(model="openai/gpt-oss-20b", max_retries=0, timeout=45))

    def chat(state):
        return {"messages": [model.invoke(state["messages"])]}

    with TemporaryDirectory() as directory:
        conn = sqlite3.connect(Path(directory) / "chat.db", check_same_thread=False)
        try:
            graph = (
                StateGraph(MessagesState)
                .add_node("chat", chat)
                .add_edge(START, "chat")
                .add_edge("chat", END)
                .compile(checkpointer=SqliteSaver(conn))
            )
            app = arvadio.create_app(
                graph,
                storage=":memory:",
                generative_ui="components",
                stream=True,
                threads=True,
            )
            with TestClient(
                app, headers={"X-Arvadio": "1", "X-Arvadio-UI": "1.0"}
            ) as client:
                tid = client.post("/api/chats").json()["id"]
                start = client.post(
                    "/api/run",
                    json={
                        "id": tid,
                        "execution": "",
                        "prompt": "Create an interactive loan calculator for $100,000 at 5% interest over 15 years.",
                    },
                )
                start.raise_for_status()
                client.get(
                    "/api/events", params={"id": tid, **start.json()}
                ).raise_for_status()
                row = client.get("/api/chat", params={"id": tid}).json()
                if row["status"] != "completed":
                    raise SystemExit(row.get("error_code") or row["status"])
                if any(
                    s["spec"]["type"] == "loan_calculator"
                    for s in row.get("surfaces", [])
                ):
                    print("Rendered a loan calculator.")
                elif row["history"][-1][1]:
                    print("Text response only. No calculator verified.")
                else:
                    raise SystemExit("No usable answer.")
        finally:
            conn.close()


if __name__ == "__main__":
    main()
