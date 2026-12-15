"""Execute the runnable example on every published guide with no API keys."""

import re
import runpy
from pathlib import Path

import pytest

import arvadio

ROOT = Path(__file__).resolve().parents[1] / "website/src/content/docs"
PAGES = sorted(ROOT.rglob("*.md*"))


@pytest.mark.parametrize("file", PAGES, ids=[str(p.relative_to(ROOT)) for p in PAGES])
def test_guide(file, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    calls = []

    def launch(agent, **options):
        for key in ("port", "host", "open_browser"):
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

        row, waiting, _ = turn(prompt="shipping")
        if waiting:
            row, _, _ = turn(answers={waiting[0].id: "Reject"})
        assert row["status"] == "completed", manager.errors
        assert row["history"][-1][0] == "assistant"
        assert row["history"][-1][1]
        expected = {
            "retrieval": "Shipping takes two days.",
            "structured-output": "**Billing** · Priority 2",
            "context": "Bonjour",
            "agents": "Two words.",
            "graphs": "Turn 1",
            "workflows": "Rejected",
            "compatibility": "1 words · 8 characters",
        }
        if file.stem in expected:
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
    runpy.run_path(str(script), run_name="__main__")
    assert len(calls) == 1
