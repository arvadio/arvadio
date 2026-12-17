"""Run with examples/interactive.py --debug --no-share on port 3030."""

import json
import shutil

from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    for width in (360, 1280):
        page = browser.new_page(viewport={"width": width, "height": 790})
        page.set_default_timeout(12000)
        calls = []
        page.on(
            "request",
            lambda req, calls=calls: (
                calls.append(req.url) if req.url.endswith("/api/run") else None
            ),
        )
        page.goto("http://127.0.0.1:3030/")
        prompt = "Private marker 42 · visit form"
        page.get_by_role("textbox", name="Message").fill(prompt)
        page.get_by_role("textbox", name="Message").press("Enter")
        page.get_by_label("City", exact=True).wait_for()
        button = page.get_by_role("button", name="Developer trace")
        button.click()
        inspector = page.get_by_role("dialog", name="Developer trace")
        inspector.get_by_text("Check a display specification").click()
        editor = inspector.get_by_label("Display JSON")
        check = inspector.get_by_role("button", name="Validate only")
        check.click()
        inspector.get_by_text("Valid v1 tree", exact=False).wait_for()
        data = json.loads(editor.input_value())
        data["props"]["data"][0]["units"] = "private-units"
        editor.fill(json.dumps(data))
        check.click()
        inspector.get_by_text("spec.props.data[0]", exact=False).wait_for()
        inspector.get_by_text("Shareable report").click()
        with page.expect_download() as result:
            inspector.get_by_text("Download report").click()
        content = result.value.path().read_text()
        assert json.loads(content)["format"] == "arvadio-trace-1"
        assert "private-units" not in content and "Private marker" not in content
        assert inspector.evaluate("(d)=>d.scrollWidth<=d.clientWidth")
        page.keyboard.press("Escape")
        assert button.evaluate("(b)=>b===document.activeElement")
        assert len(calls) == 1
        page.close()
    browser.close()
