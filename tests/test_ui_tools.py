"""Verify real graph execution and replay with offline LangChain provider doubles."""

import json
import sys
from typing import ClassVar

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph

import arvadio
from arvadio.cli import main
from examples.interactive import DemoModel

HEAD = {"X-Arvadio": "1", "X-Arvadio-UI": "1.0", "X-Arvadio-Sandbox": "motion-v1"}


def turn(client, prompt, previous=None):
    tid = previous["id"] if previous else client.post("/api/chats").json()["id"]
    r = client.post(
        "/api/run",
        json={
            "id": tid,
            "execution": previous["execution"] if previous else "",
            "prompt": prompt,
        },
    )
    assert r.is_success, r.text
    events = client.get("/api/events", params={"id": tid, **r.json()})
    state = client.get("/api/chat", params={"id": tid}).json()
    assert state["status"] == "completed", state
    return state, events.text


def graph(node):
    return (
        StateGraph(MessagesState)
        .add_node("chat", node)
        .add_edge(START, "chat")
        .compile(checkpointer=InMemorySaver())
    )


def test_exports():
    assert arvadio.get_tools("off") == []
    assert arvadio.tools == arvadio.get_tools("components")
    assert [item["function"]["name"] for item in arvadio.get_tools("full")] == [
        "render_ui",
        "create_mini_app",
        "create_custom_app",
    ]
    with pytest.raises(ValueError):
        arvadio.get_tools("unknown")


@pytest.mark.parametrize(
    "mode,prompt,kind",
    [("components", "figure", "loan_calculator"), ("full", "motion", "motion_app")],
)
@pytest.mark.parametrize("helper", [True, False])
def test_graph_native(mode, prompt, kind, helper):
    calls = []

    class LLM(DemoModel):
        def _generate(self, messages, *args, **kwargs):
            calls.append(messages)
            return super()._generate(messages, *args, **kwargs)

    llm = LLM()

    def chat(state):
        messages = state["messages"]
        reply = (
            arvadio.ui(llm).invoke(messages)
            if helper
            else llm.bind_tools(arvadio.get_tools()).invoke(messages)
        )
        return {"messages": [reply]}

    app = arvadio.create_app(graph(chat), generative_ui=mode, ui_model=llm)
    with TestClient(app, headers=HEAD) as client:
        row, events = turn(client, prompt)
        assert len(calls) == 1
        assert row["surfaces"][0]["spec"]["type"] == kind
        assert row["surfaces"][0]["index"] == 1
        assert "ui.create" in events
        if helper:
            row, _ = turn(client, prompt, row)
            assert len(calls) == 2
            assert not any(m.tool_calls for m in calls[1] if isinstance(m, AIMessage))
            assert [s["index"] for s in row["surfaces"]] == [1, 3]


class Rejected(Exception):
    status_code = 400


@pytest.mark.parametrize("wrap", [False, True])
@pytest.mark.parametrize("failure", ["schema", "provider", "broken"])
def test_text_recovery(wrap, failure, caplog):
    calls = []

    class Model(DemoModel):
        def _generate(self, messages, *args, **kwargs):
            calls.append(bool(kwargs.get("tools")))
            if kwargs.get("tools"):
                if failure == "provider":
                    raise Rejected(
                        "Failed to call a function. tool_use_failed private-token"
                    )
                answer = AIMessage(
                    content="Saved answer" if failure == "schema" else "",
                    tool_calls=[
                        {
                            "id": "bad",
                            "name": "render_ui",
                            "args": {
                                "spec": {
                                    "id": "x",
                                    "type": "kpi",
                                    "schema_version": "1.0",
                                    "props": {"unknown": "private-token"},
                                }
                            },
                        }
                    ],
                )
            else:
                answer = AIMessage(content="Plain reply")
            return ChatResult(generations=[ChatGeneration(message=answer)])

    model = Model()

    def node(state):
        return {"messages": [arvadio.invoke_ui(model, state["messages"])]}

    app = arvadio.create_app(
        graph(node) if wrap else model,
        generative_ui=arvadio.Display(mode="components", retry_without_ui=True),
        debug=True,
    )
    with TestClient(app, headers=HEAD) as client:
        row, events = turn(client, "loan")
        assert row["history"][-1] == [
            "assistant",
            "Saved answer" if failure == "schema" else "Plain reply",
        ]
        assert calls == ([True] if failure == "schema" else [True, False])
        assert "UI01" in json.dumps(row["events"])
        assert "private-token" not in json.dumps(row) + caplog.text + events
        assert not row.get("surfaces") and "ui.error" not in events


def test_cli_configuration(monkeypatch, tmp_path, capsys):
    script = tmp_path / "app.py"
    script.write_text("import arvadio\narvadio.serve(str, db='auto')")
    monkeypatch.setattr(
        sys, "argv", ["arvadio", "run", str(script), "--host", "0.0.0.0"]
    )
    with pytest.raises(SystemExit):
        main()
    error = capsys.readouterr().err
    assert "CFG01" in error and "RUN01" not in error and "#private-lan" in error
    seen = []
    monkeypatch.setattr("arvadio.cli.open_url", seen.append)
    monkeypatch.setattr(sys, "argv", ["arvadio", "docs", "errors"])
    main()
    assert seen == ["https://arvadio.github.io/errors/"]


def test_direct_prebound_keeps_one_schema_and_falls_back():
    calls = []

    class Model(DemoModel):
        def _generate(self, messages, *args, **kwargs):
            calls.append(kwargs.get("tools", []))
            if calls[-1]:
                raise Rejected("tool_use_failed")
            return ChatResult(
                generations=[ChatGeneration(message=AIMessage(content="Text result"))]
            )

    llm = Model().bind_tools(arvadio.tools)
    with TestClient(
        arvadio.create_app(
            llm, generative_ui=arvadio.Display(mode="components", retry_without_ui=True)
        ),
        headers=HEAD,
    ) as c:
        row, _ = turn(c, "show data")
        assert row["history"][-1] == ["assistant", "Text result"]
        assert [len(call) for call in calls] == [1, 0]


def test_langchain_sequence():
    from langchain_core.prompts import ChatPromptTemplate

    llm = DemoModel().bind_tools(arvadio.tools)
    chain = ChatPromptTemplate.from_messages([("human", "{input}")]) | llm
    with pytest.warns(UserWarning):
        app = arvadio.create_app(chain, generative_ui="components")
    with TestClient(app, headers=HEAD) as c:
        row, _ = turn(c, "sales dashboard")
        assert row["surfaces"][0]["spec"]["type"] == "column"


def test_no_tools_when_client_does_not_support_them():
    def node(state):
        assert not arvadio.get_tools()
        return {"messages": [arvadio.invoke_ui(DemoModel(), state["messages"])]}

    with TestClient(
        arvadio.create_app(graph(node), generative_ui="components"),
        headers={"X-Arvadio": "1"},
    ) as c:
        row, _ = turn(c, "loan")
        assert "Try a loan" in row["history"][-1][1]
        assert not row.get("surfaces")


@pytest.mark.parametrize("wrap", [False, True])
@pytest.mark.parametrize("stream", [False, True])
@pytest.mark.parametrize("version", [None, "1.0", "2.0", "invalid-props"])
def test_sqlite_version_roundtrip(tmp_path, wrap, stream, version):
    import sqlite3

    from langgraph.checkpoint.sqlite import SqliteSaver

    class Calculator(DemoModel):
        def _generate(self, messages, *args, **kwargs):
            assert not any(isinstance(m, AIMessage) and m.tool_calls for m in messages)
            if not kwargs.get("tools"):
                return ChatResult(
                    generations=[
                        ChatGeneration(message=AIMessage(content="Text answer"))
                    ]
                )
            schema = kwargs["tools"][0]["function"]
            assert "schema_version" not in json.dumps(schema)
            spec = {
                "id": "loan",
                "type": "loan_calculator",
                "props": {
                    "principal": 100000,
                    "annual_interest_percent": 5,
                    "tenure_years": 15,
                    "currency": "USD",
                },
            }
            if version == "invalid-props":
                spec["props"]["principal"] = -20
            elif version:
                spec["schema_version"] = version
            message = AIMessage(
                content="",
                tool_calls=[
                    {"name": "render_ui", "id": "call", "args": {"spec": spec}}
                ],
            )
            return ChatResult(generations=[ChatGeneration(message=message)])

    model = Calculator()
    wrapped = arvadio.ui(model)
    conn = sqlite3.connect(tmp_path / "chatbot.db", check_same_thread=False)
    try:
        app = (
            StateGraph(MessagesState)
            .add_node(
                "chat", lambda state: {"messages": [wrapped.invoke(state["messages"])]}
            )
            .add_edge(START, "chat")
            .compile(checkpointer=SqliteSaver(conn))
        )
        server = arvadio.create_app(
            app if wrap else model,
            stream=stream,
            generative_ui=arvadio.Display(mode="components", retry_without_ui=True),
        )
        with TestClient(server, headers=HEAD) as c:
            row, events = turn(
                c,
                "Create an interactive loan calculator for $100,000 at 5% interest over 15 years.",
            )
            if version in ("2.0", "invalid-props"):
                assert not row.get("surfaces") and "UI01" in str(row["events"])
                assert row["history"][-1][1] == "Text answer"
            else:
                assert row["surfaces"][0]["spec"]["schema_version"] == "1.0"
                assert "ui.create" in events
                if wrap:
                    saved = app.get_state(
                        {"configurable": {"thread_id": row["id"]}}
                    ).values["messages"][-1]
                    assert (
                        saved.response_metadata["arvadio_ui"][0]["args"]["spec"][
                            "schema_version"
                        ]
                        == "1.0"
                        and not saved.tool_calls
                    )
                again, _ = turn(c, "loan calculator", row)
                assert len(again["surfaces"]) == 2
    finally:
        conn.close()


class StreamFailure(Exception):
    body: ClassVar[dict] = {
        "error": {
            "status_code": 400,
            "code": "tool_use_failed",
            "message": "Tool call validation failed: parameters for tool render_ui /spec missing properties: schema_version",
            "failed_generation": "private-credential",
        }
    }
    request_id = "req_12345"


@pytest.mark.parametrize("wrap", [False, True])
@pytest.mark.parametrize("partial", [True, False])
def test_nested_stream_rejection(wrap, partial, caplog):
    from langchain_core.messages import AIMessageChunk
    from langchain_core.outputs import ChatGenerationChunk

    calls = []

    class Provider(DemoModel):
        def _stream(self, messages, stop=None, run_manager=None, **kwargs):
            calls.append(bool(kwargs.get("tools")))
            if kwargs.get("tools"):
                if partial:
                    yield ChatGenerationChunk(
                        message=AIMessageChunk(content="Already visible")
                    )
                raise StreamFailure(
                    "private-credential sk-secret Authorization: Bearer abc"
                )
            yield ChatGenerationChunk(message=AIMessageChunk(content="Text fallback"))

    provider = Provider()
    model = arvadio.ui(provider)
    agent = (
        graph(lambda state: {"messages": [model.invoke(state["messages"])]})
        if wrap
        else provider
    )
    with TestClient(
        arvadio.create_app(
            agent,
            debug=True,
            generative_ui=arvadio.Display(mode="components", retry_without_ui=True),
        ),
        headers=HEAD,
        base_url="http://127.0.0.1",
        client=("127.0.0.1", 5000),
    ) as c:
        row, events = turn(c, "loan calculator")
        trace = c.get("/api/trace", params={"id": row["id"]}).text
        assert row["history"][-1][1] == (
            "Already visible" if partial else "Text fallback"
        )
        assert calls == ([True] if partial else [True, False])
        for token in (
            "UI01",
            "HTTP 400",
            "tool_use_failed",
            "render_ui",
            "/spec/schema_version",
            row["execution"][:10],
        ):
            assert token in str(row["events"]) and token in caplog.text
        assert "req_12345" in trace
        for secret in ("private-credential", "sk-secret", "Bearer abc"):
            assert secret not in str(row) + events + trace + caplog.text


@pytest.mark.parametrize(
    "status,code",
    [(401, "MODEL01"), (403, "MODEL01"), (429, "MODEL02"), (503, "NET01")],
)
def test_non_retry_status(status, code):
    from arvadio._ui.model import rejected
    from arvadio.feedback import diagnosis

    exc = StreamFailure()
    exc.status_code = status
    assert not rejected(exc)
    assert diagnosis(exc)[0] == code


def test_private_trace_and_chain(caplog):
    from arvadio._ui.model import rejected
    from arvadio.feedback import diagnostics

    assert not rejected(TimeoutError("invalid tool schema"))
    assert not rejected(ValueError("application function failed"))
    try:
        try:
            raise ValueError(
                "invalid field jane@example.org postgresql://user:pass@host/db"
            )
        except ValueError as exc:
            raise RuntimeError("sensitive prompt") from exc
    except RuntimeError as exc:
        text = diagnostics(exc)
        assert (
            "ValueError" in text and "RuntimeError" in text and "invalid field" in text
        )
        assert "jane" not in text and "pass@" not in text and "sensitive" not in text
    with TestClient(arvadio.create_app(str, debug=True), headers=HEAD) as c:
        assert c.get("/api/trace?id=any").status_code == 403


def test_limit_without_tool_call_is_not_a_rejection():
    from langchain_core.messages import AIMessageChunk
    from langchain_core.outputs import ChatGenerationChunk

    class Truncated(DemoModel):
        def _stream(self, messages, **kwargs):
            yield ChatGenerationChunk(
                message=AIMessageChunk(
                    content="Beginning", response_metadata={"finish_reason": "length"}
                )
            )

    with TestClient(
        arvadio.create_app(Truncated(), generative_ui="components"), headers=HEAD
    ) as c:
        row, _ = turn(c, "loan calculator")
        assert row["limited"] and "Model output limit" in str(row["events"])
        assert "UI01" not in str(row["events"])


def test_disabled_mode_does_not_bind():
    class Plain(DemoModel):
        def bind_tools(self, *args, **kwargs):
            raise AssertionError("Unexpected tools")

    model = arvadio.ui(Plain())
    with TestClient(
        arvadio.create_app(
            graph(lambda state: {"messages": [model.invoke(state["messages"])]})
        ),
        headers=HEAD,
    ) as c:
        row, _ = turn(c, "loan calculator")
        assert not row.get("surfaces")


@pytest.mark.parametrize("debug", [True, False])
def test_async_error_context_is_filtered(debug, caplog):
    async def lookup(prompt):
        try:
            raise ConnectionError("postgresql://private:user@host/db")
        except ConnectionError as cause:
            raise RuntimeError(
                "Authorization: Bearer private-user jane@example.org"
            ) from cause

    app = arvadio.create_app(lookup, debug=debug)
    with TestClient(
        app, headers=HEAD, base_url="http://127.0.0.1", client=("127.0.0.1", 5000)
    ) as c:
        tid = c.post("/api/chats").json()["id"]
        start = c.post("/api/run", json={"id": tid, "execution": "", "prompt": "hello"})
        c.get("/api/events", params={"id": tid, **start.json()})
        row = c.get("/api/chat", params={"id": tid}).json()
        assert row["error_code"] == "NET01"
        for field in ("ConnectionError", "NET01", row["execution"][:10], "stream"):
            assert field in caplog.text and field in str(row["events"])
        assert ("error" in row) == debug
        if debug:
            assert "RuntimeError" in row["error"] and "test_ui_tools.py" in row["error"]
        for term in ("private-user", "jane@", "postgresql:", "private:user"):
            assert term not in caplog.text + json.dumps(row)


def test_explicit_policy_across_graph_turns():
    offered = []

    class Chat(DemoModel):
        def _generate(self, messages, *args, **kwargs):
            offered.append([t["function"]["name"] for t in kwargs.get("tools", [])])
            return ChatResult(
                generations=[ChatGeneration(message=AIMessage(content="Acknowledged"))]
            )

    model = arvadio.ui(Chat())

    def node(state):
        return {"messages": [model.invoke(state["messages"])]}

    app = arvadio.create_app(
        graph(node), generative_ui=arvadio.Display(mode="full", intent="explicit")
    )
    with TestClient(app, headers=HEAD) as c:
        row, _ = turn(c, "What is a chart?")
        turn(c, "/ui make a chart", row)
    assert offered[0] == []
    assert "render_ui" in offered[1]


def test_custom_registry_graph_replay_and_isolation():
    from pydantic import BaseModel

    class Reservation(BaseModel):
        nights: int

    catalog = arvadio.ComponentRegistry().register(
        "stay.summary",
        schema=Reservation,
        description="Length of the stay",
        example={"nights": 2},
        render=lambda value: {
            "type": "text",
            "id": "summary",
            "props": {"text": f"{value.nights} nights"},
        },
    )

    def node(state):
        return {
            "messages": [
                catalog.message("stay.summary", {"nights": 3}, text="Stay confirmed")
            ]
        }

    app = arvadio.create_app(
        graph(node), components=catalog, generative_ui="components"
    )
    with TestClient(app, headers=HEAD) as client:
        row, _ = turn(client, "Show my reservation")
        assert row["surfaces"][0]["spec"]["props"]["text"] == "3 nights"
        current = client.get("/api/chat", params={"id": row["id"]}).json()
        assert current["surfaces"] == row["surfaces"]
        assert current["surfaces"][0]["component"] == {
            "name": "stay.summary",
            "version": 1,
        }
        app.state.manager.registry.custom = arvadio.ComponentRegistry()
        for path in ("chat", "export"):
            saved = client.get("/api/" + path, params={"id": row["id"]}).json()
            assert not saved.get("surfaces")
            assert "Stay confirmed" in str(saved)
        stream = client.get(
            "/api/events", params={"id": row["id"], "execution": row["execution"]}
        )
        assert "ui.create" not in stream.text
        client.cookies.clear()
        assert client.get("/api/chat", params={"id": row["id"]}).status_code in {
            403,
            404,
        }


@pytest.mark.parametrize("valid", [False, True])
def test_mixed_call_keeps_business_request_without_repeating_model(valid):
    seen = []

    class Model(DemoModel):
        def _generate(self, messages, *args, **kwargs):
            seen.append([t["function"]["name"] for t in kwargs["tools"]])
            reply = AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "create_ticket",
                        "args": {"priority": 1},
                        "id": "business",
                    },
                    {
                        "name": "render_ui",
                        "args": {
                            "spec": {
                                "type": "table",
                                "id": "stock",
                                "props": {"data": [{"units": 2}]},
                            }
                            if valid
                            else {"type": "chart"}
                        },
                        "id": "display",
                    },
                ],
            )
            return ChatResult(generations=[ChatGeneration(message=reply)])

    ticket = {
        "type": "function",
        "function": {"name": "create_ticket", "parameters": {"type": "object"}},
    }
    result = arvadio.invoke_ui(Model().bind_tools([ticket]), "chart tickets")
    assert seen == [["create_ticket", "render_ui"]]
    assert [c["id"] for c in result.tool_calls if c["name"] == "create_ticket"] == [
        "business"
    ]

    from langgraph.prebuilt import ToolNode

    calls = []

    def create_ticket(priority: int):
        """Record an isolated ticket."""
        calls.append(priority)
        return "ok"

    assert [c["name"] for c in result.tool_calls] == ["create_ticket"]
    assert not calls
    graph = StateGraph(MessagesState)
    graph.add_node("tools", ToolNode([create_ticket]))
    graph.add_edge(START, "tools")
    responses = graph.compile().invoke({"messages": [result]})["messages"][1:]
    assert [m.tool_call_id for m in responses] == ["business"]
    assert calls == [1]


def test_inventory_example():
    from examples.inventory import build, options

    with TestClient(arvadio.create_app(build(), **options()), headers=HEAD) as client:
        row, _ = turn(client, "a104")
        assert row["surfaces"][0]["spec"]["children"][0]["props"]["value"] == 31
        row, _ = turn(client, "B225", row)
        assert row["surfaces"][1]["spec"]["children"][0]["props"]["value"] == 0
        row, _ = turn(client, "Z999", row)
        assert len(row["surfaces"]) == 2
        assert "No matching" in row["history"][-1][1]


def test_configured_binding_retains_factory_tags_and_tool_choice():
    from langchain_core.messages import HumanMessage, SystemMessage
    from langchain_core.runnables import RunnableBinding

    from arvadio._ui.capabilities import Registry
    from arvadio._ui.model import prepare

    seen = []

    class Model(DemoModel):
        def _generate(self, messages, stop=None, run_manager=None, **kwargs):
            seen.append((run_manager.tags, run_manager.metadata, kwargs))
            return ChatResult(
                generations=[ChatGeneration(message=AIMessage(content="done"))]
            )

    ticket = {
        "type": "function",
        "function": {"name": "create_ticket", "parameters": {"type": "object"}},
    }
    original = RunnableBinding(
        bound=Model(),
        kwargs={"tools": [ticket], "tool_choice": "create_ticket"},
        config={"tags": ["existing"]},
        config_factories=[lambda config: {"metadata": {"project": "demo"}}],
    )
    registry = Registry("components", {}, {}, None, None)
    messages = [
        SystemMessage(content=[{"type": "text", "text": "Stay concise."}]),
        HumanMessage(content="chart tickets"),
    ]
    prepared = prepare(original, messages, registry)
    assert prepared is not None
    model, enhanced, _ = prepared
    model.invoke(enhanced, config={"tags": ["turn"]})
    assert len(seen) == 1
    tags, metadata, options = seen[0]
    assert {"turn", "existing"} <= set(tags)
    assert metadata["project"] == "demo"
    assert options["tool_choice"] == "create_ticket"
    assert [t["function"]["name"] for t in options["tools"]] == [
        "create_ticket",
        "render_ui",
    ]
    assert original.kwargs["tools"] == [ticket]
    assert enhanced == messages
    assert enhanced[0].content == [{"type": "text", "text": "Stay concise."}]


@pytest.mark.parametrize(
    "projection",
    ["", "   ", "x" * 6001, {"raw": "not serialized"}, "safe aggregate: 12"],
)
def test_secondary_model_receives_only_complete_projection(projection):
    calls = []

    class Capture(DemoModel):
        def _generate(self, messages, *args, **kwargs):
            calls.append(messages[-1].text)
            return ChatResult(
                generations=[ChatGeneration(message=AIMessage(content="done"))]
            )

    def chat(state):
        return {"messages": [AIMessage(content="Original private reply")]}

    app = arvadio.create_app(
        graph(chat),
        generative_ui=arvadio.Display(
            mode="components", project=lambda prompt, answer: projection
        ),
        ui_model=Capture(),
    )
    with TestClient(app, headers=HEAD) as client:
        row, events = turn(client, "Chart private records")
        assert row["history"][-1] == ["assistant", "Original private reply"]
        if projection == "safe aggregate: 12":
            assert calls == [projection]
        else:
            assert calls == []
            assert "UI03" in events or "UI03" in str(row)


@pytest.mark.parametrize(
    "metadata",
    [
        {"finish_reason": "length"},
        {"stop_reason": "max_tokens"},
        {"finishReason": "MAX_TOKENS"},
        {"incomplete_details": {"reason": "max_output_tokens"}},
    ],
)
def test_limit_blocks_parseable_preview(metadata):
    from arvadio._ui.capabilities import Registry
    from arvadio._ui.model import surface

    reg = Registry("full", {}, {}, None, None)
    reply = AIMessage(
        content="Here is the summary",
        response_metadata=metadata,
        tool_calls=[
            {
                "name": "create_custom_app",
                "id": "preview",
                "args": {"html": "<button>Incomplete", "label": "Overview"},
            }
        ],
    )
    with pytest.raises(ValueError, match="output limit"):
        surface(reply, reg, reg.allowed(True), "run", 0)
    complete = reply.model_copy(update={"response_metadata": {}})
    assert (
        surface(complete, reg, reg.allowed(True), "run", 0)["spec"]["type"]
        == "custom_app"
    )


def test_checkpointed_truncated_app_keeps_text_without_executable_surface():
    calls = []

    def node(state):
        calls.append(1)
        return {
            "messages": [
                AIMessage(
                    content="Budget totals are available.",
                    response_metadata={"finish_reason": "length"},
                    tool_calls=[
                        {
                            "id": "preview",
                            "name": "create_custom_app",
                            "args": {
                                "label": "Budget",
                                "html": "<script>document.title='partial'",
                            },
                        }
                    ],
                )
            ]
        }

    with TestClient(
        arvadio.create_app(graph(node), generative_ui="full"), headers=HEAD
    ) as client:
        row, stream = turn(client, "Make a budget app")
        assert row["limited"]
        assert not row.get("surfaces")
        assert "ui.create" not in stream
        assert "Budget totals are available." in str(row["history"])
        assert "Preview withheld" in str(row["events"])
        assert calls == [1]


@pytest.mark.parametrize("units", [12, 120])
def test_inventory_check_graph_to_http(units):
    calls = []

    def stock(state):
        calls.append(state["messages"][-1].content)
        return {
            "messages": [
                AIMessage(
                    content="Warehouse report.",
                    tool_calls=[
                        {
                            "id": "stock",
                            "name": "render_ui",
                            "args": {
                                "type": "table",
                                "data": [{"sku": "T12", "units": units}],
                            },
                        }
                    ],
                )
            ]
        }

    def check(view):
        rows = view["props"]["data"]
        return rows == [{"sku": "T12", "units": 12}] and type(rows[0]["units"]) in (
            int,
            float,
        )

    display = arvadio.Display(
        mode="components", include=["table"], tool_schema="simple", verify_display=check
    )
    app = arvadio.create_app(graph(stock), generative_ui=display)
    with TestClient(app, headers=HEAD) as client:
        row, events = turn(client, "Show inventory table")
        assert row["history"][-1] == ["assistant", "Warehouse report."]
        assert bool(row.get("surfaces")) == (units == 12)
        assert ("ui.create" in events) == (units == 12)
        assert calls == ["Show inventory table"]
