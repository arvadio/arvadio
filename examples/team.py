import streamlit as st
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph

import claris


class Draft(MessagesState):
    chars: int
    words: int


@st.cache_resource
def build():
    graph = StateGraph(Draft)
    graph.add_node("supervisor", lambda s: {})
    graph.add_edge(START, "supervisor")
    graph.add_node("length", lambda s: {"chars": len(s["messages"][-1].text)})
    graph.add_node("editor", lambda s: {"words": len(s["messages"][-1].text.split())})
    graph.add_node(
        "report",
        lambda s: {
            "messages": [("assistant", f"{s['words']} words · {s['chars']} characters")]
        },
    )
    for node in ("length", "editor"):
        graph.add_edge("supervisor", node)
    graph.add_edge(["length", "editor"], "report")
    return graph.compile(checkpointer=InMemorySaver())


if __name__ == "__main__":
    claris.serve(
        agent=build(),
        agent_names={
            "supervisor": "Supervisor",
            "length": "Typesetter",
            "editor": "Editor",
        },
    )
