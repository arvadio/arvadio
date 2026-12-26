"""Offline trace walkthrough. Run arvadio run examples/warehouse.py --debug --no-share."""

from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.tools import tool
from langgraph.graph import START, MessagesState, StateGraph

import arvadio


@tool
def inventory(sku: str) -> int:
    """Return available units from a local example catalog."""
    return {"T12": 12, "G19": 4}.get(sku, 0)


def check(state, config):
    question = state["messages"][-1].text
    sku = next((key for key in ("T12", "G19") if key in question.upper()), None)
    if sku:
        count = inventory.invoke({"sku": sku}, config=config)
        answer = f"**{sku}** has **{count} units** available.\n\nThis is a stock check. No units have been reserved."
    else:
        answer = "Which product should I check? Try T12 or G19."
    model = FakeListChatModel(responses=[answer])
    return {"messages": [model.invoke(state["messages"], config=config)]}


graph = StateGraph(MessagesState)
graph.add_node("check_stock", check)
graph.add_edge(START, "check_stock")
app = graph.compile()

if __name__ == "__main__":
    arvadio.serve(
        app,
        title="Warehouse",
        description="Check current stock before placing an order.",
        suggestions=["How many T12 units are available?", "Check stock for G19"],
    )
