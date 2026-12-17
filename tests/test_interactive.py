import json

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import HumanMessage, SystemMessage

import arvadio
from arvadio._ui.schema import KINDS, validate
from examples.interactive import DemoModel, sample

HEAD = {"X-Arvadio": "1", "X-Arvadio-UI": "1.0"}


def run(client, prompt, tid=None, execution="", **extra):
    tid = tid or client.post("/api/chats").json()["id"]
    r = client.post(
        "/api/run", json=dict(id=tid, execution=execution, prompt=prompt, **extra)
    )
    assert r.status_code == 200, r.text
    result = client.get("/api/events", params={"id": tid, **r.json()})
    row = client.get("/api/chat", params={"id": tid}).json()
    assert row["status"] == "completed", row
    return row, result.text


@pytest.mark.parametrize("mode", [True, False, None, "yes", "on", [], 1])
def test_modes(mode):
    with pytest.raises(ValueError, match="components"):
        arvadio.create_app(str, generative_ui=mode)


@pytest.mark.parametrize(
    "mode,client,prompt,enabled",
    [
        (None, True, "loan", False),
        ("off", True, "loan", False),
        ("components", False, "loan", False),
        ("components", True, "hello", False),
        ("components", True, "loan", True),
        ("full", True, "loan", True),
        ("components", True, "mini-app", True),
    ],
)
def test_capture(mode, client, prompt, enabled):
    seen = []

    class Capture(DemoModel):
        def _generate(self, messages, *args, **kwargs):
            seen.append((messages, kwargs.get("tools", [])))
            return super()._generate(messages, *args, **kwargs)

    kwargs = {} if mode is None else {"generative_ui": mode}
    app = arvadio.create_app(
        Capture(),
        input_mapper=lambda s: [SystemMessage("Existing"), HumanMessage(s)],
        **kwargs,
    )
    with TestClient(app, headers=HEAD if client else {"X-Arvadio": "1"}) as c:
        row, sse = run(c, prompt)
        assert len(seen) == 1
        messages, tools = seen[0]
        assert messages == [SystemMessage("Existing"), HumanMessage(prompt)]
        assert bool(tools) == enabled
        assert "create_mini_app" not in json.dumps(tools)
        assert bool(row.get("surfaces")) == enabled
        if enabled:
            assert "ui.create" in sse and "ui.complete" in sse
        else:
            assert messages[0].text == "Existing"


def test_state_and_action(tmp_path):
    path = tmp_path / "chat.sqlite"
    with TestClient(
        arvadio.create_app(DemoModel(), generative_ui="components", storage=path),
        headers=HEAD,
    ) as c:
        row, _ = run(c, "visit form")
        cookies = c.cookies
        tid = row["id"]
        item = row["surfaces"][0]
        event = {
            "schema_version": "1.0",
            "component_id": "demo",
            "message_id": item["message_id"],
            "payload": {"city": "Pune", "period": "Afternoon"},
            "revision": 0,
        }
        assert c.put("/api/ui?id=" + tid, json=event).status_code == 200
        assert c.put("/api/ui?id=" + tid, json=event).status_code == 409
        event["revision"] = 1
        action = {**event, "action_id": "submit", "confirmed": True}
        body = {"id": tid, "execution": row["execution"], "action": action}
        h = {"Idempotency-Key": "hello"}
        assert c.post("/api/run", json=body).status_code == 422
        one = c.post("/api/run", json=body, headers=h)
        assert one.status_code == 200, one.text
        assert c.post("/api/run", json=body, headers=h).json() == one.json()
        c.get("/api/events", params={"id": tid, **one.json()})
        assert "Pune" in c.get("/api/chat?id=" + tid).json()["history"][-1][1]
    for mode in ("components", "off"):
        with TestClient(
            arvadio.create_app(DemoModel(), generative_ui=mode, storage=path),
            cookies=cookies,
            headers=HEAD,
        ) as c:
            row = c.get("/api/chat?id=" + tid).json()
            if mode == "off":
                assert "surfaces" not in row
            else:
                assert row["surfaces"][0]["state"]["city"] == "Pune"
            c.cookies.clear()
            assert (
                c.put("/api/ui?id=" + tid, json=event).status_code == 404
                if mode != "off"
                else True
            )


def test_shape():
    for spec in [
        {"type": "html"},
        {"type": "text", "props": {"onclick": "bad"}},
        {"type": "text", "props": {"text": "x" * 40000}},
        {"type": "kpi", "props": {"expression": ["self"]}},
        {"type": "loan_calculator", "props": {"tenure_years": 0}},
    ]:
        with pytest.raises(ValueError):
            validate({"id": "self", "schema_version": "1.0", **spec}, KINDS, {}, {})
    for prompt in ["loan", "investment", "map", "dashboard", "form", "document"]:
        validate(
            {"id": "demo", "schema_version": "1.0", **sample(prompt)}, KINDS, {}, {}
        )


def test_optional_model():
    with TestClient(
        arvadio.create_app(
            lambda p: "Answer", ui_model=DemoModel(), generative_ui="components"
        ),
        headers=HEAD,
    ) as c:
        row, _ = run(c, "dashboard")
        assert row["surfaces"][0]["index"] == 1
        assert row["history"][-1][1] == "Answer"


@pytest.mark.parametrize(
    "mode,header,expected",
    [("components", True, False), ("full", False, False), ("full", True, True)],
)
def test_isolated_capability(mode, header, expected):
    headers = HEAD | ({"X-Arvadio-Sandbox": "motion-v1"} if header else {})
    with TestClient(
        arvadio.create_app(DemoModel(), generative_ui=mode), headers=headers
    ) as c:
        row, sse = run(c, "motion simulation")
        assert (row["surfaces"][0]["spec"]["type"] == "motion_app") == expected
        assert ("motion_app" in sse) == expected
        if expected:
            del c.headers["X-Arvadio-Sandbox"]
            assert c.get("/api/chat?id=" + row["id"]).json().get("surfaces") == []


def test_revocation(tmp_path):
    denied = set()
    policy = arvadio.Production(
        lambda r: arvadio.Principal("org", "dev"), lambda p, op: op not in denied, "v1"
    )
    with TestClient(
        arvadio.create_app(
            DemoModel(),
            generative_ui="components",
            production=policy,
            storage=tmp_path / "ui.db",
        ),
        base_url="https://example.org",
        headers=HEAD,
    ) as c:
        row, _ = run(c, "loan calculator")
        assert row["surfaces"]
        denied.add("ui:loan_calculator")
        assert not c.get("/api/chat?id=" + row["id"]).json()["surfaces"]
        assert (
            "ui.create"
            not in c.get(
                "/api/events", params={"id": row["id"], "execution": row["execution"]}
            ).text
        )
        row, _ = run(c, "loan calculator")
        assert not row.get("surfaces")


def test_business_tools():
    from arvadio._ui.capabilities import Registry
    from arvadio._ui.model import prepare

    original = {
        "type": "function",
        "function": {
            "name": "lookup",
            "parameters": {"type": "object", "properties": {}},
        },
    }
    model = DemoModel().bind(tools=[original])
    bound, _, _ = prepare(model, "loan", Registry("components", {}, {}, None, None))
    assert bound.kwargs["tools"][0] == original
    assert len(model.kwargs["tools"]) == 1


@pytest.mark.parametrize("adapter", ["crewai", "autogen", "pydantic_ai"])
def test_external_adapter(adapter):
    from types import SimpleNamespace

    class Agent:
        async def kickoff_async(self, inputs):
            return SimpleNamespace(raw=inputs["prompt"])

        async def run(self, task):
            return SimpleNamespace(
                messages=[SimpleNamespace(content=task)], output=task
            )

    with TestClient(
        arvadio.serve(Agent, adapter=adapter, asgi=True), headers=HEAD
    ) as c:
        row, _ = run(c, "test")
        assert row["history"][-1][1] == "test"


def test_custom_alias_and_trace():
    class Cards(DemoModel):
        def _generate(self, *args, **kwargs):
            response = super()._generate(*args, **kwargs)
            call = response.generations[0].message.tool_calls[0]
            call["args"]["spec"] = {
                "id": "c",
                "type": "sales",
                "props": {"label": "Total", "value": 7},
                "schema_version": "1.0",
            }
            return response

    with TestClient(
        arvadio.serve(
            Cards(),
            asgi=True,
            debug=True,
            generative_ui="components",
            components={"sales": {"description": "Total sales", "renderer": "kpi"}},
        ),
        headers=HEAD,
        base_url="http://127.0.0.1",
        client=("127.0.0.1", 5000),
    ) as c:
        row, _ = run(c, "sales dashboard")
        assert row["surfaces"][0]["types"]["c"] == "kpi"
        trace = c.get("/api/trace?id=" + row["id"])
        assert trace.json()["usage"]["models"] == 1
        assert "sales dashboard" not in trace.text


def test_client_catalog():
    seen = []

    class ClientModel(DemoModel):
        def _generate(self, messages, *args, **kwargs):
            seen.append(kwargs.get("tools", []))
            return super()._generate(messages, *args, **kwargs)

    with TestClient(
        arvadio.serve(ClientModel(), generative_ui="components", asgi=True),
        headers=HEAD | {"X-Arvadio-Components": "text"},
    ) as c:
        row, _ = run(c, "loan calculator")
        assert "loan_calculator" not in json.dumps(seen)
        assert not row.get("surfaces")
        assert row["history"][-1][1] == "Explore these sample values."
        assert any("UI01" in e["label"] for e in row["events"])
        assert c.get("/api/trace?id=" + row["id"]).status_code == 403


def test_plain_agent_no_shadow_call():
    def echo(message):
        return message

    with pytest.warns(UserWarning, match="text responses"):
        app = arvadio.serve(echo, asgi=True, generative_ui="full")
    with TestClient(app, headers=HEAD) as client:
        row, _ = run(client, "loan calculator")
        assert row["history"][-1][1] == "loan calculator"
        assert not row.get("surfaces")


def test_clipped_and_cyclic_formulas():
    spec = {
        "schema_version": "1.0",
        "type": "kpi",
        "id": "result",
        "props": {"expression": ["result", 1, "add"]},
    }
    with pytest.raises(ValueError):
        validate(spec, KINDS, {}, {})
    spec["props"] = {"expression": [1] * 33}
    with pytest.raises(ValueError):
        validate(spec, KINDS, {}, {})


@pytest.mark.parametrize("kind", ["histogram", "heatmap", "candlestick"])
def test_advanced_chart(kind):
    spec = {"id": "sample", "schema_version": "1.0", **sample(kind)}
    validate(spec, KINDS, {}, {})
    broken = spec["props"]["data"][0]
    broken[
        {"heatmap": "intensity", "candlestick": "high", "histogram": "close"}[kind]
    ] = "missing"
    with pytest.raises(ValueError):
        validate(spec, KINDS, {}, {})


def test_custom_preview_requires_full_mode_and_sandbox():
    for mode, isolated in [("components", True), ("full", False), ("full", True)]:
        headers = HEAD | ({"X-Arvadio-Sandbox": "motion-v1"} if isolated else {})
        with TestClient(
            arvadio.create_app(DemoModel(), generative_ui=mode), headers=headers
        ) as client:
            row, events = run(client, "custom workshop")
            expected = mode == "full" and isolated
            assert ("custom_app" in events) == expected
            if expected:
                assert "<script>" in row["surfaces"][0]["spec"]["props"]["html"]
                del client.headers["X-Arvadio-Sandbox"]
                assert client.get("/api/chat?id=" + row["id"]).json()["surfaces"] == []
            policy = client.get("/arvadio-preview.html").headers[
                "content-security-policy"
            ]
            assert "sandbox allow-scripts;" in policy and "default-src 'none'" in policy
            assert (
                "script-src 'self';"
                in client.get("/").headers["content-security-policy"]
            )


@pytest.mark.parametrize(
    "kind,html",
    [("custom_app", " "), ("custom_app", "x" * 30001), ("text", "<p>Hi</p>")],
)
def test_custom_source_validation(kind, html):
    with pytest.raises(ValueError):
        validate(
            {
                "schema_version": "1.0",
                "id": "demo",
                "type": kind,
                "props": {"html": html, "label": "Demo"},
            },
            {kind},
            {},
            {},
        )


def test_conditional_submission_rechecks_ancestors_and_stale_draft():
    from fastapi import HTTPException

    from arvadio._ui.capabilities import Registry
    from arvadio._ui.events import verify
    from arvadio._ui.schema import Action

    spec = {
        "schema_version": "1.0",
        "type": "form",
        "id": "visit",
        "props": {"action": "submit"},
        "children": [
            {"type": "checkbox", "id": "show"},
            {
                "type": "column",
                "id": "extra",
                "props": {"visible_if": "show"},
                "children": [
                    {"type": "input", "id": "note", "props": {"required": True}}
                ],
            },
            {"type": "input", "id": "more", "props": {"visible_if": "note"}},
        ],
    }
    row = {
        "status": "completed",
        "surfaces": [
            {
                "message_id": "answer",
                "revision": 0,
                "spec": spec,
                "types": {
                    "visit": "form",
                    "show": "checkbox",
                    "extra": "column",
                    "note": "input",
                    "more": "input",
                },
            }
        ],
    }

    def submit(**values):
        event = Action(
            schema_version="1.0",
            message_id="answer",
            component_id="visit",
            payload=values,
            revision=0,
            action_id="submit",
            confirmed=True,
        )
        return verify(row, event, Registry("components", {}, {}, None, None))

    with pytest.raises(HTTPException) as caught:
        submit(show=False, note="private", more="also hidden")
    assert caught.value.status_code == 422
    assert submit(show=False)
    with pytest.raises(HTTPException):
        submit(show=True)
    assert submit(show=True, note="ok", more="visible")


@pytest.mark.parametrize(
    "value", ["20270228", "2028-W01-1", "2027-02-29", "2027-04-31", "2027-01-01T00:00Z"]
)
def test_date_matches_browser_calendar_format(value):
    from arvadio._ui.schema import Props, check_state

    fields = {"arrival": ("date", Props(required=True))}
    with pytest.raises(ValueError):
        check_state(fields, {"arrival": value}, True)
    check_state(fields, {"arrival": "2028-02-29"}, True)
    check_state(fields, {"arrival": ""}, False)
    with pytest.raises(ValueError):
        check_state(fields, {"arrival": ""}, True)
