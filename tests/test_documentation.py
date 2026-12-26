"""Exercise the exact snippets shipped in the playground guides."""

import base64
import re
import sys
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import FakeListChatModel

import arvadio

DOCS = Path(__file__).resolve().parents[1] / "website/src/content/docs"
PAGES = sorted(
    p
    for p in DOCS.rglob("*.md*")
    if "## Try it locally" in p.read_text(encoding="utf8") or p.stem == "overview"
)


@pytest.mark.parametrize("page", PAGES, ids=lambda p: str(p.relative_to(DOCS)))
def test_guide(page, tmp_path, monkeypatch):
    text = page.read_text(encoding="utf8")
    assert "##" in text
    example = re.search(r'```python title="app.py"\n(.*?)\n```', text, re.DOTALL)
    assert example
    code = compile(example[1], str(page), "exec")
    if "Development branch" in text and "dev" not in arvadio.__version__:
        pytest.skip("Source-only example")
    if page.stem == "openai":
        monkeypatch.setenv("OPENAI_MODEL", "offline")

        def fake_openai(name):
            assert name == "openai:offline"
            return FakeListChatModel(responses=["hello"])

        monkeypatch.setattr("langchain.chat_models.init_chat_model", fake_openai)
    monkeypatch.chdir(tmp_path)
    main = ModuleType("main")
    main.llm = main.app = FakeListChatModel(responses=["hello"])
    apps = []

    def collect(agent, host, port, browser, opts):
        apps.append(arvadio.create_app(agent, **opts))

    monkeypatch.setitem(sys.modules, "main", main)
    with patch("arvadio.cli.start", collect):
        exec(code, {})  # noqa: S102 - committed examples run as test code
    if "arvadio.serve(" not in example[1]:
        return
    (app,) = apps
    with TestClient(
        app,
        base_url="http://127.0.0.1",
        client=("127.0.0.1", 5000),
        headers={"x-arvadio": "1"},
    ) as c:
        assert c.get("/api/config").is_success
        if (
            page.stem
            not in ("threads", "langgraph", "uploads", "tool-activity", "overview")
            or "generative-ui" in page.parts
        ):
            return
        tid = c.post("/api/chats").json()["id"]
        data = {"id": tid, "execution": "", "prompt": "T12"}
        expected = ["Question 1", "Question 2"]
        if page.stem == "uploads":
            data["files"] = [
                {
                    "name": "items.csv",
                    "data": base64.b64encode(b"sku,units\nT12,12\nT13,3\n").decode(),
                }
            ]
            expected = ["items.csv contains 2 records."]
        if page.stem == "tool-activity":
            expected = ["12 available"]
        if page.stem == "overview":
            data["prompt"] = "Where is my invoice?"
            expected = ["Billing team"]
        for answer in expected:
            response = c.post("/api/run", json=data)
            assert response.is_success, response.text
            stream = c.get("/api/events", params={"id": tid, **response.json()})
            assert stream.is_success
            row = c.get("/api/chat", params={"id": tid}).json()
            assert row["history"][-1] == ["assistant", answer], row
            data["execution"] = row["execution"]
