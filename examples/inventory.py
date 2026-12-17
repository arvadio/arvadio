"""Read-only stock lookup. Run arvadio run examples/inventory.py --no-share."""

from langchain_core.messages import AIMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from pydantic import BaseModel, Field, model_validator

import arvadio

# Synthetic snapshot. Replace only the lookup with your authorized stock service.
STOCK = {"A104": (48, 17), "B225": (9, 9)}


class Stock(BaseModel):
    sku: str = Field(pattern=r"^[A-Z][0-9]{3}$")
    on_hand: int = Field(ge=0)
    reserved: int = Field(ge=0)

    @model_validator(mode="after")
    def check_count(self):
        if self.reserved > self.on_hand:
            raise ValueError("Reserved quantity exceeds physical stock")
        return self

    @property
    def available(self):
        return self.on_hand - self.reserved


@tool
def inventory_lookup(sku: str) -> dict | None:
    """Find a single SKU in the sample stock report."""
    if sku not in STOCK:
        return None
    total, reserved = STOCK[sku]
    return Stock(sku=sku, on_hand=total, reserved=reserved).model_dump()


def inventory_card(item: Stock) -> dict:
    return {
        "id": "stock",
        "type": "card",
        "props": {"label": item.sku},
        "children": [
            {
                "id": "available",
                "type": "kpi",
                "props": {
                    "label": "Available",
                    "value": item.available,
                    "unit": "units",
                },
            },
            {
                "id": "detail",
                "type": "text",
                "props": {"text": f"{item.on_hand} on hand · {item.reserved} reserved"},
            },
        ],
    }


components = arvadio.ComponentRegistry().register(
    "warehouse.inventory",
    version=1,
    schema=Stock,
    render=inventory_card,
    description="Available units after reservations, from an authorized stock lookup.",
    example={"sku": "A104", "on_hand": 48, "reserved": 17},
)


def lookup(state: MessagesState):
    sku = state["messages"][-1].text.strip().upper()
    record = inventory_lookup.invoke({"sku": sku})
    if record is None:
        return {
            "messages": [
                AIMessage(content="No matching stock record. Try A104 or B225.")
            ]
        }
    count = Stock.model_validate(record).available
    return {
        "messages": [
            components.message(
                "warehouse.inventory",
                record,
                text=f"{sku} has {count} units available.",
            )
        ]
    }


def build():
    return (
        StateGraph(MessagesState)
        .add_node("lookup", lookup)
        .add_edge(START, "lookup")
        .compile(checkpointer=InMemorySaver())
    )


def options():
    return {
        "title": "Stock desk",
        "brand": "Warehouse",
        "suggestions": ["A104", "B225", "Z999"],
        "generative_ui": "components",
        "components": components,
        "playground": arvadio.Playground(
            welcome="Check stock by SKU",
            new_chat="New lookup",
            attachments=False,
            composer_note="Sample inventory · read only",
        ),
    }


if __name__ == "__main__":
    arvadio.serve(build(), **options())
