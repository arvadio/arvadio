import streamlit as st
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.types import interrupt

import claris


@st.cache_resource
def build():
    def review(state):
        choice = interrupt(
            {
                "question": "Publish this draft?",
                "details": state["messages"][-1].text,
                "choices": ["Approve", "Reject"],
            }
        )
        if choice == "Reject":
            return {"messages": [("assistant", "Rejected")]}
        details = interrupt(
            {
                "question": "Provide the edition as JSON",
                "format": "json",
                "example": {"edition": 2},
            }
        )
        return {"messages": [("assistant", f"{choice} · {details}")]}

    return (
        StateGraph(MessagesState)
        .add_node("review", review)
        .add_edge(START, "review")
        .compile(checkpointer=InMemorySaver())
    )


if __name__ == "__main__":
    claris.serve(agent=build(), description="Enter a draft for review.")
