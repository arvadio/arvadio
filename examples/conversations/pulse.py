"""Render synthetic service metrics offline with a LangChain chat model."""

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult

import arvadio

samples = [182, 194, 210, 810, 1240, 975, 460, 235, 186]


class Monitor(BaseChatModel):
    @property
    def _llm_type(self):
        return "sample-monitor"

    def bind_tools(self, tools, **kwargs):
        return self.bind(tools=tools, **kwargs)

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        if kwargs.get("tools"):
            points = [
                {"time": f"09:{5 * i:02}", "ms": v} for i, v in enumerate(samples)
            ]
            spec = {
                "id": "latency",
                "type": "chart",
                "schema_version": "1.0",
                "props": {
                    "label": "Search latency · p95 in milliseconds",
                    "kind": "area",
                    "xKey": "time",
                    "yKey": "ms",
                    "data": points,
                },
            }
            reply = AIMessage(
                content="Search slowed down at **09:15 UTC**. The slowest interval peaked at **1,240 ms**, just over six times the starting value. By 09:40 it was back to 186 ms.",
                tool_calls=[
                    {"name": "render_ui", "args": {"spec": spec}, "id": "search1"}
                ],
            )
        else:
            reply = AIMessage(
                content="**Team update**\n\nSearch was slower than usual from 09:15 to 09:30 UTC. The last two samples are below our 250 ms target. We’re checking what changed before the spike.\n\nI’d keep monitoring before closing the incident."
                if "update" in messages[-1].text.lower()
                else "Ask for a search latency chart or a team update."
            )
        return ChatResult(generations=[ChatGeneration(message=reply)])


if __name__ == "__main__":
    arvadio.serve(
        Monitor(),
        generative_ui="components",
        title="Pulse · On call",
        description="Investigate search performance · Sample telemetry",
        suggestions=[
            "Search felt slow after 9. Can you chart p95 and tell me if it recovered?"
        ],
        share=False,
    )
