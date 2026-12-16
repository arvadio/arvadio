"""Pause a recruiting workflow. No calendar or email service is connected."""

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.types import interrupt

import arvadio

slots = {"Tue · 10:00 am London": "2:30 pm", "Wed · 11:30 am London": "4:00 pm"}


def schedule(state):
    if "maya" not in state["messages"][-1].text.lower():
        return {
            "messages": [
                (
                    "assistant",
                    "Ask about Maya’s design interview to see shared availability.",
                )
            ]
        }
    selection = interrupt(
        {
            "question": "Maya and both designers have two openings. Which works for you?",
            "details": "45 minutes · London is on summer time. Tuesday starts at 2:30 pm in Bengaluru, Wednesday at 4 pm.",
            "choices": [*slots, "Skip for now"],
        }
    )
    if selection not in slots:
        reply = "I’ve left the interview unscheduled."
    else:
        reply = (
            f"**Draft invitation · Product design interview**\n\n{selection} · {slots[selection]} Bengaluru\n\n"
            "Hi Maya, we’d love to hear about a project you took from research to launch. "
            "Please bring one case study. We’ll leave the last 15 minutes for your questions.\n\n"
            "_Draft only. No invitation sent._"
        )
    return {"messages": [("assistant", reply)]}


if __name__ == "__main__":
    graph = (
        StateGraph(MessagesState)
        .add_node("schedule", schedule)
        .add_edge(START, "schedule")
        .compile(checkpointer=InMemorySaver())
    )
    arvadio.serve(
        graph,
        title="Studio recruiting",
        description="Coordinate a design panel · Sample calendars",
        suggestions=[
            "Can you find 45 minutes for Maya’s portfolio interview? She’s in Bengaluru and the panel is in London."
        ],
        share=False,
    )
