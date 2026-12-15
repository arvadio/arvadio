import sqlite3
import time
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, MessagesState, StateGraph

import arvadio


def build():
    Path(".arvadio").mkdir(exist_ok=True)
    saver = SqliteSaver(
        sqlite3.connect(".arvadio/checkpoints.db", check_same_thread=False)
    )

    def finish(state):
        time.sleep(2)
        return {"messages": [("assistant", "Completed the saved draft.")]}

    graph = StateGraph(MessagesState)
    graph.add_node("prepare", lambda s: {"messages": [("assistant", "Draft saved.")]})
    graph.add_node("finish", finish)
    return (
        graph.add_edge(START, "prepare")
        .add_edge("prepare", "finish")
        .compile(checkpointer=saver)
    )


if __name__ == "__main__":
    arvadio.serve(
        agent=build(),
        storage=".arvadio/index.db",
        description="Restart the server while finish runs, then continue the saved draft.",
    )
