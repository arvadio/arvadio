"""Execute the runnable example on every published guide with no API keys."""

import re
import runpy
import sys
from pathlib import Path

import pytest

import arvadio

ROOT = Path(__file__).resolve().parents[1] / "website/src/content/docs"
PAGES = sorted(ROOT.rglob("*.md*"))


@pytest.mark.parametrize("file", PAGES, ids=[str(p.relative_to(ROOT)) for p in PAGES])
def test_guide(file, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    calls = []
    source = file.read_text()
    if file.stem == "index":
        source = (ROOT / "examples.mdx").read_text().split('```python title="app.py"')[
            0
        ] + source
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setitem(sys.modules, "main", None)
    del sys.modules["main"]
    for name, content in re.findall(
        r'```(?:python|text) title="(main.py|policies.txt)"\n(.*?)\n```',
        source,
        re.DOTALL,
    ):
        (tmp_path / name).write_text(content)
    if "init_chat_model(" in source:
        # Exercise the documented pipeline, replacing only network calls.
        from langchain_core.embeddings import DeterministicFakeEmbedding
        from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
        from langchain_core.messages import AIMessage
        from langchain_core.runnables import RunnableLambda

        class Model(GenericFakeChatModel):
            def bind_tools(self, tools, **kwargs):
                return self

            def with_structured_output(self, schema, **kwargs):
                return RunnableLambda(
                    lambda _: schema(
                        queue="Billing", priority=2, summary="Duplicate charge"
                    )
                )

        responses = [AIMessage(content="Packed, awaiting pickup")]
        if file.stem == "agents":
            responses.insert(
                0,
                AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "order_status",
                            "args": {"order_id": "A104"},
                            "id": "lookup",
                        }
                    ],
                ),
            )
        monkeypatch.setenv("CHAT_MODEL", "test:offline")
        monkeypatch.setenv("OPENAI_MODEL", "offline-fixture")
        monkeypatch.setenv("EMBEDDING_MODEL", "test:offline")
        monkeypatch.setattr(
            "langchain.chat_models.init_chat_model",
            lambda model: Model(messages=iter(responses), disable_streaming=True),
        )
        monkeypatch.setattr(
            "langchain.embeddings.init_embeddings",
            lambda model: DeterministicFakeEmbedding(size=16),
        )

    def launch(agent, **options):
        for key in ("port", "host", "open_browser", "share"):
            options.pop(key, None)
        app = arvadio.create_app(agent, **options)
        manager = app.state.manager
        calls.append(app)
        tid = manager.store.create("test")

        def turn(**body):
            old = manager.store.get("test", tid)
            worker = manager.submit("test", tid, old["execution"], **body)
            worker.join(10)
            assert not worker.is_alive()
            return manager.view("test", tid)

        prompts = {
            "quickstart": "  a104  ",
            "context": "31",
            "agents": "Where is order A104?",
            "send": "A10, B20",
            "store": "SLA",
            "functional": "CB-104",
            "command": "invoice",
            "tools": "express",
            "structured-output": "Duplicate charge",
        }
        if file.relative_to(ROOT).as_posix() == "generative-ui/custom-tools.md":
            row, waiting, _ = turn(prompt="components")
            assert row["history"][-1][1] == "render_ui"
        elif file.stem == "uploads":
            doc = arvadio.UploadedFile(
                "policy.txt", "text/plain", b"Shipping takes two days."
            )
            row, waiting, _ = turn(prompt="shipping", files=(doc,))
        else:
            row, waiting, _ = turn(prompt=prompts.get(file.stem, "shipping"))
        if waiting:
            row, _, _ = turn(answers={waiting[0].id: "Reject"})
        assert row["status"] == "completed", manager.errors
        assert row["history"][-1][0] == "assistant"
        assert row["history"][-1][1]
        expected = {
            "retrieval": "**Shipping** · Shipping takes two days.",
            "structured-output": "**Billing** · P2\n\nDuplicate charge",
            "quickstart": "Packed",
            "context": "Review required.",
            "agents": "Packed, awaiting pickup",
            "graphs": "## Shift handover\n\n- shipping",
            "tools": "1–2 business days",
            "functional": "12 units available",
            "command": "Suggested queue: Billing",
            "store": "Service level agreement",
            "send": "A10: 3\n\nB20: 0",
            "workflows": "Rejected",
            "compatibility": "1 words · 8 characters",
        }
        if file.relative_to(ROOT).as_posix() == "generative-ui/compatibility.md":
            assert row["history"][-1][1] == "Missing tools: render_ui"
        elif file.stem in expected:
            assert row["history"][-1][1] == expected[file.stem]
        if file.stem == "agents":
            assert any(
                e["type"] == "tool" and e["status"] == "completed"
                for e in row["events"]
            )

    monkeypatch.setattr(arvadio, "serve", launch)
    blocks = re.findall(
        r'```python title="app.py"\n(.*?)\n```', file.read_text(), re.DOTALL
    )
    assert len(blocks) == 1

    script = tmp_path / "app.py"
    script.write_text(blocks[0])
    try:
        runpy.run_path(str(script), run_name="__main__")
    finally:
        sys.modules.pop("main", None)
    assert len(calls) == 1


def test_readme_starter_matches_runnable_guide():
    readme = (ROOT.parents[3] / "README.md").read_text()
    starter = re.search(r"```python\n(.*?)\n```", readme, re.DOTALL)
    assert starter is not None
    assert (
        f'```python title="app.py"\n{starter[1]}\n```'
        in (ROOT / "quickstart.md").read_text()
    )


def test_implementation_guide_covers_public_contract():
    import inspect
    from dataclasses import fields

    guide = (ROOT / "api-internals.md").read_text()
    names = set(arvadio.__all__)
    for function in (arvadio.serve, arvadio.create_app):
        names.update(inspect.signature(function).parameters)
    names.update(f.name for f in fields(arvadio.Production))
    assert sorted(n for n in names - {"options"} if f"`{n}`" not in guide) == []


def test_component_catalog_and_tool_examples():
    import json

    from langchain_core.messages import AIMessage

    from arvadio._ui.capabilities import Registry
    from arvadio._ui.model import surface
    from arvadio._ui.schema import KINDS

    guide = (ROOT / "components.md").read_text()
    for kind in (*KINDS, "motion_app"):
        assert f"| `{kind}` |" in guide
    registry = Registry("components", {}, {}, None, None)
    answers = re.findall(r"```json\n(.*?)\n```", guide, re.DOTALL)
    assert len(answers) >= 4
    for block in answers:
        message = AIMessage(
            content="",
            tool_calls=[
                {"id": "example", "name": "render_ui", "args": json.loads(block)}
            ],
        )
        assert (
            surface(message, registry, registry.allowed(), "example", 0)["spec"][
                "schema_version"
            ]
            == "1.0"
        )
