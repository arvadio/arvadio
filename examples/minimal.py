import streamlit as st
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph

import claris


@st.cache_resource
def build():
    def reply(state):
        model = FakeListChatModel(
            responses=[
                f"Turn {len(state['messages']) // 2 + 1} · You said {state['messages'][-1].text}"
            ],
            sleep=0.035,
        )
        return {"messages": [model.invoke(state["messages"])]}

    return (
        StateGraph(MessagesState)
        .add_node("reply", reply)
        .add_edge(START, "reply")
        .compile(checkpointer=InMemorySaver())
    )


if __name__ == "__main__":
    claris.serve(
        agent=build(),
        description="What’s on your mind?",
        suggestions=[
            "Brainstorm ideas",
            "Write a draft",
            "Explain code",
            "Plan a trip",
        ],
    )
