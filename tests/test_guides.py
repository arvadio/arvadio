"""Exercise the published snippets using an offline model in place of Groq."""

import re
import runpy
import sys
from pathlib import Path
from types import ModuleType

from langchain_core.language_models.fake_chat_models import FakeListChatModel
from streamlit.testing.v1 import AppTest


def snippets(path):
    return re.findall(
        r'```python(?: title="([^"]+)")?\n(.*?)```', path.read_text(), re.DOTALL
    )


def test_snippets(monkeypatch, tmp_path):
    docs = Path("docs")
    code = next(
        code for title, code in snippets(docs / "quickstart.md") if title == "main.py"
    )
    module = tmp_path / "main.py"
    module.write_text(code)
    main = ModuleType("main")
    main.__dict__.update(runpy.run_path(str(module)))
    monkeypatch.setitem(sys.modules, "main", main)
    monkeypatch.chdir(tmp_path)
    paths = [
        Path(__file__).resolve().parents[1] / "README.md",
        *(Path(__file__).resolve().parents[1] / "docs").glob("*.md"),
    ]
    count = 0
    for path in paths:
        for title, code in snippets(path):
            compile(code, str(path), "exec")
            if title in ("main.py", "A node in main.py") or "db=" in code:
                continue
            app = AppTest.from_string(code, default_timeout=10).run()
            assert not app.exception and not app.error and app.chat_input, path
            count += 1
    assert count >= 9


def test_groq_guide(monkeypatch, tmp_path):
    groq = ModuleType("langchain_groq")
    groq.ChatGroq = lambda model: FakeListChatModel(responses=["received"])
    dotenv = ModuleType("dotenv")
    dotenv.load_dotenv = lambda: None
    monkeypatch.setitem(sys.modules, "dotenv", dotenv)
    monkeypatch.setitem(sys.modules, "langchain_groq", groq)
    files = dict(snippets(Path("docs/groq.md")))
    module = tmp_path / "main.py"
    module.write_text(files["main.py"])
    backend = runpy.run_path(str(module))
    try:
        result = backend["app"].invoke(
            {"messages": [("user", "test")]}, {"configurable": {"thread_id": "proof"}}
        )
        assert result["messages"][-1].text == "received"
        assert backend["app"].checkpointer.conn is backend["conn"]
    finally:
        backend["conn"].close()
