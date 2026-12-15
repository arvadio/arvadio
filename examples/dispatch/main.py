"""Read-only tracking workflow with a small local shipment catalog."""

import re

from langgraph.graph import START, MessagesState, StateGraph

SHIPMENTS = {
    "A104": ("Packed", "Awaiting carrier pickup"),
    "B225": ("In transit", "Arrived at the regional hub"),
    "C310": ("Delivered", "Signed for at reception"),
}


def lookup(state: MessagesState):
    question = state["messages"][-1].text.upper()
    match = re.search(r"\b[A-Z][0-9]{3}\b", question)
    if not match:
        answer = "Enter the four-character order ID, for example A104."
    elif match[0] not in SHIPMENTS:
        answer = "No shipment found. Check the ID on the order receipt."
    else:
        status, note = SHIPMENTS[match[0]]
        answer = f"**{match[0]} · {status}**\n\n{note}."
    return {"messages": [("assistant", answer)]}


builder = StateGraph(MessagesState)
builder.add_node("lookup", lookup)
builder.add_edge(START, "lookup")
app = builder.compile()
