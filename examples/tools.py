import streamlit as st
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.config import get_stream_writer
from langgraph.graph import START, MessagesState, StateGraph

import claris


@tool
def count_words(text: str) -> int:
    """Count words in a draft."""
    return len(text.split())


@st.cache_resource
def build():
    def editor(state):
        get_stream_writer()({"type": "status", "message": "Checking draft length"})
        count = count_words.invoke({"text": state["messages"][-1].text})
        return {"messages": [("assistant", f"Word count is **{count}**.")]}

    return (
        StateGraph(MessagesState)
        .add_node("editor", editor)
        .add_edge(START, "editor")
        .compile(checkpointer=InMemorySaver())
    )


if __name__ == "__main__":
    claris.serve(agent=build(), agent_names={"editor": "Editor"})
