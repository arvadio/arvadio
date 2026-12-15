import re
from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_snippets():
    paths = [Path("README.md"), *Path("docs").glob("*.md")]
    count = 0
    for path in paths:
        for code in re.findall(r"```python\n(.*?)```", path.read_text(), re.DOTALL):
            app = AppTest.from_string(code, default_timeout=10).run()
            assert not app.exception and not app.error and app.chat_input, path
            count += 1
    assert count >= 5
