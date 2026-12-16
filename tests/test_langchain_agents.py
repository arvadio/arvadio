"""Run LangChain's actual agent loop through Arvadio without provider credentials."""

import pytest
from fastapi.testclient import TestClient
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import BaseModel

import arvadio


class Ticket(BaseModel):
    queue: str
    internal_note: str


def lookup(order: str) -> str:
    """Look up a shipment."""
    return f"{order} arrived"


class SupportModel(BaseChatModel):
    structured: bool = False

    @property
    def _llm_type(self):
        return "support-fixture"

    def bind_tools(self, tools, **kwargs):
        return self.bind(tools=tools)

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        last = messages[-1]
        if isinstance(last, ToolMessage):
            reply = AIMessage(content=f"Confirmed: {last.content}")
        else:
            assert kwargs["tools"]
            args = (
                {"queue": "Billing", "internal_note": "staff-only"}
                if self.structured
                else {"order": last.text}
            )
            reply = AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "Ticket" if self.structured else "lookup",
                        "id": "call-" + last.text,
                        "args": args,
                    }
                ],
            )
        return ChatResult(generations=[ChatGeneration(message=reply)])


def turn(client, row, text):
    result = client.post(
        "/api/run",
        json={"id": row["id"], "execution": row.get("execution", ""), "prompt": text},
    )
    assert result.is_success, result.text
    events = client.get("/api/events", params={"id": row["id"], **result.json()})
    assert '"done":true' in events.text
    state = client.get("/api/chat", params={"id": row["id"]}).json()
    assert state["status"] == "completed", state
    return state, events.text


@pytest.mark.parametrize("saved", [True, False])
@pytest.mark.parametrize("stream", [True, False])
def test_agent_tool_loop(saved, stream):
    agent = create_agent(
        SupportModel(), tools=[lookup], checkpointer=InMemorySaver() if saved else None
    )
    with TestClient(
        arvadio.create_app(agent, stream=stream), headers={"X-Arvadio": "1"}
    ) as c:
        row = c.post("/api/chats").json()
        expected = []
        for order in ("A104", "B225"):
            row, _ = turn(c, row, order)
            expected.extend(
                [["user", order], ["assistant", f"Confirmed: {order} arrived"]]
            )
            assert row["history"] == expected


def test_agent_structured_output():
    agent = create_agent(
        SupportModel(structured=True), response_format=ToolStrategy(Ticket)
    )

    def public(state):
        return [
            ("user", m.text) for m in state["messages"] if isinstance(m, HumanMessage)
        ] + [("assistant", state["structured_response"].queue)]

    with TestClient(
        arvadio.create_app(agent, history_mapper=public, stream=False),
        headers={"X-Arvadio": "1"},
    ) as c:
        row, events = turn(c, c.post("/api/chats").json(), "invoice")
        assert row["history"] == [["user", "invoice"], ["assistant", "Billing"]]
        assert "staff-only" not in events


def test_langgraph_parallel_order_reconciliation():
    """Map 100 warehouse records, reduce them once, and show only the public answer."""
    from operator import add
    from typing import Annotated

    from langgraph.graph import START, MessagesState, StateGraph
    from langgraph.types import Send

    class Orders(MessagesState):
        amounts: Annotated[list[int], add]

    def dispatch(state):
        return [Send("warehouse", {"units": n}) for n in range(1, 101)]

    def reconcile(state):
        amounts = state["amounts"]
        return {
            "messages": [
                AIMessage(content=f"{len(amounts)} warehouses, {sum(amounts)} units")
            ]
        }

    graph = (
        StateGraph(Orders)
        .add_node("warehouse", lambda state: {"amounts": [state["units"]]})
        .add_node("reconcile", reconcile)
        .add_conditional_edges(START, dispatch, ["warehouse"])
        .add_edge("warehouse", "reconcile")
        .compile(checkpointer=InMemorySaver())
    )
    with TestClient(arvadio.create_app(graph), headers={"X-Arvadio": "1"}) as c:
        for _ in range(2):
            row, _ = turn(c, c.post("/api/chats").json(), "Inventory")
            assert row["history"] == [
                ["user", "Inventory"],
                ["assistant", "100 warehouses, 5050 units"],
            ]
