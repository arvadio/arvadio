"""Offline LangGraph demo. Run arvadio run examples/graph_ui.py --no-share."""

from interactive import DemoModel
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph

import arvadio

model = DemoModel()
MODE = "components"


def chat(state: MessagesState):
    reply = arvadio.invoke_ui(model, state["messages"], mode=MODE)
    return {"messages": [reply]}


graph = StateGraph(MessagesState)
graph.add_node("chat", chat)
graph.add_edge(START, "chat")
graph.add_edge("chat", END)
app = graph.compile(checkpointer=InMemorySaver())

if __name__ == "__main__":
    arvadio.serve(
        app,
        title="Interactive graph",
        suggestions=["Loan calculator", "Sales dashboard", "Investment calculator"],
        generative_ui=MODE,
        share=False,
    )
