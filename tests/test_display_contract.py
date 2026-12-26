import inspect
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from pydantic import BaseModel

import arvadio
from arvadio import terminal
from arvadio._ui.capabilities import Registry
from arvadio._ui.model import definitions, relevant, surface


def test_config_and_signature():
    for name, parameter in inspect.signature(arvadio.create_app).parameters.items():
        assert (
            inspect.signature(arvadio.serve).parameters[name].default
            == parameter.default
        )
    app = arvadio.create_app(
        str, playground=arvadio.Playground(attachments=False, chat_width=707)
    )
    with TestClient(app, headers={"x-arvadio": "1"}) as c:
        layout = c.get("/api/config").json()["playground"]
        assert layout["chat_width"] == 707 and not layout["attachments"]
    with pytest.raises(ValueError):
        arvadio.Playground(favicon="//example.org/logo.png")


@pytest.mark.parametrize("width", [32, 40, 64, 80, 120])
def test_terminal(width, monkeypatch, capsys):
    monkeypatch.setenv("COLUMNS", str(width))
    monkeypatch.setenv("NO_COLOR", "1")
    terminal.ready(
        Path("例.py"),
        "http://127.0.0.1:8501",
        None,
        ui=arvadio.Display(mode="full"),
        threads=False,
        personal=True,
    )
    text = capsys.readouterr().out
    assert "http://127.0.0.1:8501" in text and "all local browsers" in text
    assert "Full (experimental previews)" in text and "Off" in text
    assert "\x1b" not in text


def test_custom_composition():
    class Ticket(BaseModel):
        count: int

    catalog = arvadio.ComponentRegistry().register(
        "support.queue",
        schema=Ticket,
        render=lambda t: {
            "type": "text",
            "id": "queue",
            "props": {"text": str(t.count)},
        },
        example={"count": 1},
        description="Number waiting",
    )
    assert catalog.preview("support.queue", {"count": 2})["props"]["text"] == "2"
    for props in [{"count": "2"}, {"count": 2, "extra": 1}]:
        with pytest.raises(ValueError):
            catalog.preview("support.queue", props)
    reg = Registry(
        "components",
        {},
        {},
        None,
        None,
        arvadio.Display(mode="components", intent="explicit"),
        catalog,
    )
    assert not relevant("show chart", reg) and relevant("/ui show queue", reg)
    tools = definitions(reg.allowed(), reg)
    assert (
        "support.queue"
        in tools[0]["function"]["parameters"]["properties"]["spec"]["properties"][
            "type"
        ]["enum"]
    )
    item = surface(
        message({"id": "tickets", "type": "support.queue", "props": {"count": 9}}),
        reg,
        reg.allowed(),
        "run",
        0,
    )
    assert item["spec"]["props"]["text"] == "9"


def message(spec, others=()):
    return AIMessage(
        content="",
        tool_calls=[
            {"name": "render_ui", "args": {"spec": spec}, "id": "chart"},
            *others,
        ],
    )


def test_repair_boundary():
    calls = []

    def repair(node, reason):
        calls.append(reason)
        node["props"]["yKey"] = "units"
        return node

    raw = {
        "id": "trend",
        "type": "chart",
        "props": {
            "kind": "line",
            "xKey": "month",
            "yKey": "wrong",
            "data": [{"month": "Apr", "units": 4}],
        },
    }

    def attempt(fn, others=()):
        reg = Registry(
            "components",
            {},
            {},
            None,
            None,
            arvadio.Display(mode="components", repair=fn),
        )
        return surface(message(raw, others), reg, reg.allowed(), "run", 0)

    assert attempt(repair)["spec"]["props"]["yKey"] == "units"
    with pytest.raises(ValueError):
        attempt(repair, [{"name": "send", "args": {}, "id": "action"}])
    assert len(calls) == 1

    def rewrite(node, reason):
        node["props"]["data"][0]["units"] = 6
        return repair(node, reason)

    with pytest.raises(ValueError, match="protected"):
        attempt(rewrite)
    with pytest.raises(ValueError, match="Bad series"):
        attempt(lambda *_: 1 / 0)
    assert raw["props"]["data"][0]["units"] == 4


@pytest.mark.parametrize(
    "args",
    [
        {
            "type": "chart",
            "xKey": "day",
            "yKey": "orders",
            "kind": "bar",
            "data": [{"day": "Mon", "orders": 12}],
        },
        {"type": "table", "data": [{"sku": "A", "units": 12}]},
        {
            "type": "form",
            "fields": [
                {"label": "City", "type": "input", "required": True},
                {"label": "Delivery", "type": "date"},
            ],
        },
    ],
)
def test_flat_contract(args):
    reg = Registry(
        "components",
        {},
        {},
        None,
        None,
        arvadio.Display(mode="components", tool_schema="simple"),
    )

    def show(value):
        model_reply = AIMessage(
            content="", tool_calls=[{"name": "render_ui", "args": value, "id": "call"}]
        )
        return surface(model_reply, reg, reg.allowed(), "r", 0)["spec"]

    node = show(args)
    assert node["schema_version"] == "1.0" and node["id"] == "result"
    if args["type"] == "form":
        assert node["children"][0]["props"]["required"] is True
        assert node["children"][1]["type"] == "date"
    else:
        assert node["props"]["data"] == args["data"]
    with pytest.raises(ValueError):
        show({**args, "html": "disallowed"})
    reg.display = arvadio.Display(
        mode="components", tool_schema="simple", exclude=[args["type"]]
    )
    with pytest.raises(ValueError):
        show(args)


def test_chart_failure_reports_path_without_data():
    reg = Registry("components", {}, {}, None, None)
    raw = {
        "id": "weekly",
        "type": "chart",
        "props": {
            "xKey": "day",
            "yKey": "orders",
            "data": [{"day": "Mon", "orders": "private-text"}],
        },
    }
    with pytest.raises(ValueError) as error:
        surface(message(raw), reg, reg.allowed(), "run", 0)
    assert "spec.props.data[0]" in str(error.value)
    assert "private-text" not in str(error.value)


def test_simple_form_requires_field_type():
    from arvadio._ui.simple import Presentation

    with pytest.raises(ValueError, match="fields.0.type"):
        Presentation.model_validate(
            {"type": "form", "fields": [{"label": "Delivery Date"}]}
        )


def test_storage_reporting_keeps_path_private(tmp_path):
    app = arvadio.create_app(str, storage=tmp_path / "private-name.sqlite")
    assert app.state.persistence == {
        "metadata": "SQLite",
        "checkpoints": "None",
        "history": "Separate browser histories",
    }
    assert arvadio.create_app(str).state.persistence["metadata"] == "Memory"


def test_table_correction_is_opt_in_and_does_not_touch_actions():
    args = {
        "type": "table",
        "data": [{"branch": "North", "confirmed": 0, "pending": 51}],
        "kind": "table",
        "xKey": "branch",
        "yKey": "confirmed",
    }
    reg = Registry("components", {}, {}, None, None)

    def show(value, *extra):
        reply = AIMessage(
            content="",
            tool_calls=[{"name": "render_ui", "args": value, "id": "ui"}, *extra],
        )
        return surface(reply, reg, reg.allowed(), "r", 0)["spec"]["props"]["data"]

    reg.display = arvadio.Display(mode="components", tool_schema="simple")
    with pytest.raises(ValueError):
        show(args)
    reg.display = reg.display.model_copy(update={"drop_table_chart_hints": True})
    assert show(args) == args["data"]
    assert "kind" in args
    for patch in (
        {"html": "unexpected"},
        {"data": []},
        {"xKey": {}},
        {"kind": "a" * 65},
    ):
        with pytest.raises(ValueError):
            show({**args, **patch})
    with pytest.raises(ValueError):
        show(args, {"name": "send", "args": {}, "id": "business"})


@pytest.mark.parametrize(
    ("prompt", "expected"),
    [
        ("Affiche le formulaire de contact", "form"),
        ("Erstelle ein Formular zur Anmeldung", "form"),
        ("नया फ़ॉर्म दिखाओ", "form"),
        ("連絡先フォームを表示", "form"),
        ("把清单做成表单", "form"),
        ("Crie uma tabela de receitas", "table"),
        ("اعرض جدول المواعيد", "table"),
        ("Crea un grafico dei costi", "chart"),
        ("Laat een lijngrafiek zien", "chart"),
        ("売上を表にまとめる", "table"),
    ],
)
def test_multilingual_tool_available(prompt, expected):
    from arvadio._ui.model import select

    reg = Registry(
        "components",
        {},
        {},
        None,
        None,
        arvadio.Display(mode="components", tool_schema="simple"),
    )
    assert relevant(prompt, reg)
    tools = definitions(select(prompt, reg.allowed(), reg), reg)
    assert expected in tools[0]["function"]["parameters"]["properties"]["type"]["enum"]


@pytest.mark.parametrize(
    "prompt",
    [
        "Explain photosynthesis",
        "What is a formula?",
        "What does portable mean?",
        "Bonjour",
        "How is performance measured?",
    ],
)
def test_plain_conversation_does_not_offer_tools(prompt):
    assert not relevant(prompt, Registry("components", {}, {}, None, None))


@pytest.mark.parametrize(
    ("prompt", "kind"),
    [
        ("Plot a chart for revenue", "chart"),
        ("Tabla de ventas", "table"),
        ("Show a table of errors", "table"),
        ("フォームを作成", "form"),
    ],
)
def test_simple_specific_schema_matches_runtime(prompt, kind):
    from arvadio._ui.model import select

    reg = Registry(
        "components",
        {},
        {},
        None,
        None,
        arvadio.Display(mode="components", tool_schema="simple"),
    )
    tool = definitions(select(prompt, reg.allowed(), reg), reg)[0]["function"]
    schema = tool["parameters"]
    props = schema["properties"]
    assert props["type"]["enum"] == [kind]
    assert "fields" in props if kind == "form" else "fields" not in props
    assert ("xKey" in props) == (kind == "chart")
    if kind == "chart":
        assert {"xKey", "yKey"} <= set(schema["required"])
        assert props["xKey"]["type"] == "string"
    key = "fields" if kind == "form" else "data"
    assert props[key]["minItems"] == 1
    assert key in schema["required"]
    assert "example" in tool["description"].lower()


def test_flat_mixed_prompt_retains_choices_and_authority():
    from arvadio._ui.model import select

    reg = Registry(
        "components",
        {},
        {},
        None,
        None,
        arvadio.Display(mode="components", tool_schema="simple"),
    )
    prompt = "Table of traffic and a chart"
    assert {"chart", "table"} <= set(select(prompt, reg.allowed(), reg))
    assert not definitions(select("Draw a chart", ("table",), reg), reg)


def test_flat_tool_instructions_have_no_sample_business_facts():
    reg = Registry(
        "components",
        {},
        {},
        None,
        None,
        arvadio.Display(mode="components", tool_schema="simple"),
    )
    fn = definitions(reg.allowed(), reg)[0]["function"]
    assert '"Fri"' not in fn["description"]
    assert '"pen"' not in fn["description"]
    assert '"data":[' not in fn["description"]
    assert '"label":"Field"' not in fn["description"]


def test_startup_catalog(capsys):
    from rich.console import Console

    console = Console(width=30, force_terminal=False)
    for mode in ["off", "components", "full"]:
        terminal.guidance(console, mode)
        text = capsys.readouterr().out
        if mode == "off":
            assert not text
            continue
        assert "render_ui" in text and f"/interactive/#{mode}-mode" in text
        for tool in ["create_custom_app", "create_mini_app"]:
            assert (tool in text) == (mode == "full")
    for schema in ["simple", "compact", "typed"]:
        display = arvadio.Display(mode="full", include=["table"], tool_schema=schema)
        terminal.guidance(console, Registry("full", {}, {}, None, None, display))
        text = capsys.readouterr().out
        assert "table" in text
        assert not any(
            key in text
            for key in ["create_custom_app", "create_mini_app", "chart", "slider"]
        )


@pytest.mark.parametrize(
    "term", ["Balkengrafik", "Liniendiagramm", "Säulendiagramme", "Kreisgrafiken"]
)
def test_chart_compounds(term):
    from arvadio._ui.simple import requested

    assert requested(f"Zeige eine {term} für den Umsatz") == {"chart"}
    assert not requested("Das Grafikteam ist im Büro.")


@pytest.mark.parametrize("schema", ["simple", "compact", "typed"])
def test_server_checks_display_facts_before_rendering(schema):
    from arvadio._ui.model import DisplayVerificationError, render_message

    def confirm(spec):
        rows = spec["props"].pop("data")
        return rows == [{"units": 12}]

    def reply(units):
        rows = [{"units": units}]
        if schema == "simple":
            return AIMessage(
                content="Requested report.",
                tool_calls=[
                    {
                        "name": "render_ui",
                        "args": {"type": "table", "data": rows},
                        "id": "table",
                    }
                ],
            )
        return message({"type": "table", "id": "stock", "props": {"data": rows}})

    reg = Registry(
        "components",
        {},
        {},
        None,
        None,
        arvadio.Display(mode="components", tool_schema=schema, verify_display=confirm),
    )
    item = surface(reply(12), reg, reg.allowed(), "run", 0)
    assert item["spec"]["props"]["data"] == [{"units": 12}]
    with pytest.raises(DisplayVerificationError):
        surface(reply(13), reg, reg.allowed(), "run", 0)
    results = []
    original = reply(13)
    before = original.model_dump()
    assert render_message(original, reg, False, "run", 0, results)
    assert not results and original.model_dump() == before


def test_display_verification_fails_closed(caplog):
    from arvadio._ui.model import render_message

    def unavailable(spec):
        raise OSError("sensitive customer information")

    async def async_callback(spec):
        return True

    for callback in [
        unavailable,
        async_callback,
        lambda spec: "yes",
        lambda spec: None,
    ]:
        reg = Registry(
            "components",
            {},
            {},
            None,
            None,
            arvadio.Display(mode="components", verify_display=callback),
        )
        results = []
        render_message(
            message({"id": "label", "type": "text", "props": {"text": "Hi"}}),
            reg,
            False,
            "run",
            0,
            results,
        )
        assert not results
    assert "sensitive customer information" not in caplog.text


def test_simple_contract_rejects_ambiguous_records():
    from arvadio._ui.simple import Presentation

    with pytest.raises(ValueError, match="same column"):
        Presentation(type="table", data=[{"North": 51}, {"South": 34}])
    assert (
        Presentation(
            type="table",
            data=[{"region": "North", "n": 51}, {"n": 34, "region": "South"}],
        ).data[1]["n"]
        == 34
    )
    for label in ["Date de début", " DATE DE DÉBUT ", " "]:
        with pytest.raises(ValueError, match="distinct"):
            Presentation(
                type="form",
                fields=[
                    {"type": "date", "label": "Date de début"},
                    {"type": "date", "label": label},
                ],
            )
