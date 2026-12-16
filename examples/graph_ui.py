"""Offline LangGraph demo. Run arvadio run examples/graph_ui.py --no-share."""

from interactive import DemoModel
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph

import arvadio

model = arvadio.ui(DemoModel())


def chat(state: MessagesState):
    reply = model.invoke(state["messages"])
    return {"messages": [reply]}


graph = StateGraph(MessagesState)
graph.add_node("chat", chat)
graph.add_edge(START, "chat")
graph.add_edge("chat", END)
app = graph.compile(checkpointer=InMemorySaver())

if __name__ == "__main__":
    arvadio.serve(
        app,
        title="Meridian",
        description="Explore a sample business, month by month.",
        suggestions=["Show revenue trends", "Loan calculator", "Investment calculator"],
        generative_ui="components",
        share=False,
    )
