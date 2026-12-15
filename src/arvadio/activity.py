"""Collect only presentation fields from LangChain callbacks."""

import re
from threading import RLock
from time import time

from langchain_core.callbacks import BaseCallbackHandler


def safe(value: str) -> str:
    return re.sub(
        r'(?i)(?:\b(?:api[_-]?key|token|password|authorization|secret|bearer)\b[\s"\x27:=]+(?:bearer )?[^,\s}]+|sk-[\w-]+)',
        "[hidden]",
        value[:500],
    )


class Activity(BaseCallbackHandler):
    run_inline = True

    def __init__(self, publish, names, details, redact):
        self.publish, self.names, self.details, self.redact = (
            publish,
            names,
            details,
            redact,
        )
        self.lock = RLock()
        self.events = {}
        self.parents = {}

    def start(
        self, kind, name, run_id, parent_run_id=None, metadata=None, detail=None, **kw
    ):
        with self.lock:
            rid, parent = str(run_id), str(parent_run_id or "")
            self.parents[rid] = parent
            node = (metadata or {}).get("langgraph_node")
            if kind == "node" and name != node and name not in self.names:
                return
            if kind == "node" and name in self.names:
                kind = "agent"
            while parent and parent not in self.events:
                parent = self.parents.get(parent, "")
            self.events[rid] = {
                "run_id": rid,
                "parent_run_id": parent,
                "type": kind,
                "label": safe(self.names.get(name, name or kind)),
                "status": "running",
                "started_at": time(),
                "sequence": len(self.events),
            }
            self.detail(rid, detail)
            self.publish(list(self.events.values()))

    def detail(self, rid, value):
        if self.details and value is not None:
            try:
                text = safe(str(self.redact(str(value))))
            except Exception:  # noqa: BLE001 - optional user callback
                text = "[hidden]"
            self.events[rid].setdefault("details", []).append(text)

    def end(self, rid, status="completed", detail=None):
        with self.lock:
            if str(rid) in self.events:
                self.events[str(rid)].update(status=status, ended_at=time())
                self.detail(str(rid), detail)
                self.publish(list(self.events.values()))

    def on_chain_start(self, serialized, inputs, *, name=None, **kw):
        self.start("node", name, **kw)

    def on_chain_end(self, outputs, *, run_id, **kw):
        self.end(run_id)

    def on_chain_error(self, error, *, run_id, **kw):
        from langgraph.errors import GraphInterrupt

        self.end(run_id, "waiting" if isinstance(error, GraphInterrupt) else "failed")

    def on_tool_start(self, serialized, input_str, *, name=None, **kw):
        self.start(
            "tool", name or (serialized or {}).get("name"), detail=input_str, **kw
        )

    def on_tool_end(self, output, *, run_id, **kw):
        self.end(run_id, detail=getattr(output, "content", output))

    on_tool_error = on_chain_error

    def on_llm_start(self, serialized, prompts, *, name=None, **kw):
        self.start("model", name or "Generating reply", **kw)

    on_chat_model_start = on_llm_start
    on_llm_end = on_chain_end
    on_llm_error = on_chain_error

    def on_custom_event(self, name, data, *, run_id, **kw):
        if name == "arvadio_status" and isinstance(data, str):
            from uuid import uuid4

            rid = uuid4().hex
            self.start("progress", data, rid, parent_run_id=run_id)
            self.end(rid)
