"""Offline model fixture. Replace DemoModel() with a tool-capable chat model."""

import json

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult

import arvadio


def sample(prompt):
    prompt = prompt.lower()
    if "form" in prompt:
        return {
            "type": "form",
            "props": {"label": "Request a visit", "action": "submit"},
            "children": [
                {
                    "type": "input",
                    "id": "city",
                    "props": {"label": "City", "required": True},
                },
                {
                    "type": "select",
                    "id": "period",
                    "props": {"label": "Time", "options": ["Morning", "Afternoon"]},
                },
                {
                    "type": "checkbox",
                    "id": "access",
                    "props": {"label": "Add visitor access instructions"},
                },
                {
                    "type": "column",
                    "id": "details",
                    "props": {"visible_if": "access"},
                    "children": [
                        {
                            "type": "input",
                            "id": "instructions",
                            "props": {"label": "Access instructions", "required": True},
                        }
                    ],
                },
            ],
        }
    if "motion" in prompt or "simulation" in prompt:
        return {"type": "text", "props": {"text": "Motion preview unavailable."}}
    if "investment" in prompt:
        return {
            "type": "column",
            "children": [
                {
                    "type": "number",
                    "id": "base",
                    "props": {"label": "Initial amount", "value": 1000, "min": 1},
                },
                {
                    "type": "slider",
                    "id": "rate",
                    "props": {
                        "label": "Annual rate (%)",
                        "value": 5,
                        "min": 0,
                        "max": 20,
                    },
                },
                {
                    "type": "kpi",
                    "id": "balance",
                    "props": {
                        "label": "After ten years",
                        "unit": "USD",
                        "expression": [
                            "base",
                            1,
                            "rate",
                            100,
                            "divide",
                            "add",
                            10,
                            "power",
                            "multiply",
                        ],
                    },
                },
            ],
        }
    if "map" in prompt and "heatmap" not in prompt:
        return {
            "type": "map",
            "props": {
                "label": "Stops",
                "data": [
                    {"lat": 19, "lon": 73, "label": "Mumbai"},
                    {"lat": 51, "lon": 0, "label": "London"},
                ],
            },
        }
    if "document" in prompt:
        return {
            "type": "document",
            "props": {"label": "Draft", "text": "Our launch is scheduled for Monday."},
        }
    for kind in ("histogram", "heatmap", "candlestick"):
        if kind in prompt:
            return {
                "type": "chart",
                "props": {
                    "label": kind.title() + " example",
                    "kind": kind,
                    "xKey": "day",
                    "yKey": "close",
                    "data": [
                        {
                            "day": day,
                            "open": 20 + i,
                            "low": 19 + i,
                            "high": 24 + i,
                            "close": 22 + i,
                            "intensity": i + 1,
                        }
                        for i, day in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri"))
                    ],
                },
            }
    if "revenue" in prompt.lower():
        months = [
            "Jan",
            "Feb",
            "Mar",
            "Apr",
            "May",
            "Jun",
            "Jul",
            "Aug",
            "Sep",
            "Oct",
            "Nov",
            "Dec",
        ]
        values = [
            18400,
            21200,
            19900,
            24800,
            27400,
            26100,
            29600,
            33900,
            31500,
            36600,
            38300,
            42800,
        ]
        data = [{"Month": m, "Revenue": v} for m, v in zip(months, values, strict=True)]
        return {
            "type": "column",
            "children": [
                {
                    "type": "row",
                    "id": "metrics",
                    "children": [
                        {
                            "type": "kpi",
                            "id": "last",
                            "props": {"label": "December revenue", "value": "$42,800"},
                        },
                        {
                            "type": "kpi",
                            "id": "delta",
                            "props": {"label": "Month over month", "value": "+11.7%"},
                        },
                        {
                            "type": "kpi",
                            "id": "annual",
                            "props": {
                                "label": "Annual revenue",
                                "value": f"${sum(values):,}",
                            },
                        },
                    ],
                },
                {
                    "type": "chart",
                    "id": "trend",
                    "props": {
                        "label": "Monthly revenue · USD",
                        "kind": "area",
                        "xKey": "Month",
                        "yKey": "Revenue",
                        "data": data,
                    },
                },
                {
                    "type": "table",
                    "id": "ledger",
                    "props": {"label": "Monthly results", "data": data},
                },
            ],
        }
    if "dashboard" in prompt:
        data = [
            {"month": "Jan", "sales": 42},
            {"month": "Feb", "sales": 54},
            {"month": "Mar", "sales": 48},
        ]
        return {
            "type": "column",
            "children": [
                {
                    "type": "chart",
                    "id": "trend",
                    "props": {
                        "label": "Units sold",
                        "kind": "bar",
                        "xKey": "month",
                        "yKey": "sales",
                        "data": data,
                    },
                },
                {
                    "type": "table",
                    "id": "records",
                    "props": {"label": "Monthly figures", "data": data},
                },
            ],
        }
    return {
        "type": "loan_calculator",
        "props": {
            "label": "Loan estimate",
            "principal": 12000,
            "annual_interest_percent": 0,
            "tenure_years": 1,
            "currency": "USD",
        },
    }


class DemoModel(BaseChatModel):
    @property
    def _llm_type(self):
        return "arvadio-fixture"

    def bind_tools(self, tools, **kwargs):
        return self.bind(tools=tools, **kwargs)

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        prompt = next(m.text for m in reversed(messages) if m.type == "human")
        if prompt.startswith("Submitted form "):
            answer = AIMessage(
                content="Received your request for "
                + json.loads(prompt.split(": ", 1)[1])["city"]
                + "."
            )
        elif "custom" in prompt.lower() and any(
            t["function"]["name"] == "create_custom_app"
            for t in kwargs.get("tools", [])
        ):
            answer = AIMessage(
                content="Adjust the headcount to plan your workshop budget.",
                tool_calls=[
                    {
                        "name": "create_custom_app",
                        "id": "budget",
                        "args": {
                            "label": "Workshop planner",
                            "html": """<!doctype html><style>body{font:18px system-ui;background:#171622;color:white;padding:6%}output{display:block;font-size:3rem;color:#c5b7ff}</style>
                <h2>Workshop budget</h2><label>Guests <input type=range min=1 max=100 value=20></label>
                <output></output><p>$25 per guest + $120 room hire</p>
                <script>const guests=document.querySelector('input');function update(){document.querySelector('output').value='$'+(120+25*guests.value)}guests.oninput=update;update()</script>""",
                        },
                    }
                ],
            )
        elif ("motion" in prompt.lower() or "simulation" in prompt.lower()) and any(
            t["function"]["name"] == "create_mini_app" for t in kwargs.get("tools", [])
        ):
            answer = AIMessage(
                content="Play the sample path.",
                tool_calls=[
                    {
                        "name": "create_mini_app",
                        "id": "path",
                        "args": {
                            "label": "Motion study",
                            "seconds": 3,
                            "points": [
                                [0, 90],
                                [25, 35],
                                [50, 20],
                                [75, 35],
                                [100, 90],
                            ],
                        },
                    }
                ],
            )
        elif kwargs.get("tools"):
            spec = {"id": "demo", "schema_version": "1.0", **sample(prompt)}
            answer = AIMessage(
                content="**December was the strongest month.** Revenue grew by $4,500 from November, closing the year at $42,800."
                if "revenue" in prompt.lower()
                else "Explore these sample values.",
                tool_calls=[
                    {"name": "render_ui", "args": {"spec": spec}, "id": "demo1"}
                ],
            )
        else:
            answer = AIMessage(
                content="Try a loan calculator, investment calculator, sales dashboard, map, document or form."
            )
        return ChatResult(generations=[ChatGeneration(message=answer)])


if __name__ == "__main__":
    arvadio.serve(
        DemoModel(),
        generative_ui="full",
        title="Interactive examples",
        suggestions=[
            "Loan calculator",
            "Sales dashboard",
            "Investment calculator",
            "Visit form",
        ],
    )
