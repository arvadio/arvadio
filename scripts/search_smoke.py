"""Exercise the built documentation with a synthetic local-only traceback."""

import json
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

url = sys.argv[1]
version = json.loads(
    (Path(__file__).resolve().parents[1] / "website/package.json").read_text()
)["version"]
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    for width in (375, 1280):
        page = browser.new_page(viewport={"width": width, "height": 780})
        errors = []
        requests = []
        page.on("pageerror", lambda error, errors=errors: errors.append(str(error)))
        page.on(
            "request",
            lambda r, requests=requests: requests.append(r.url + (r.post_data or "")),
        )
        page.set_default_timeout(8000)
        page.goto(url)
        assert page.title() == "Arvadio — AI Agent Development Toolkit"
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.locator("button[data-open-modal]").click()
        query = page.locator("#starlight__search input").first
        query.fill("arvadio threds")
        panel = page.locator(".lookup")
        panel.locator("a[href='/chat-history/']").first.wait_for()
        panel.locator("input").uncheck()
        assert query.input_value() == "arvadio threds"
        assert not panel.locator("a[href='/chat-history/']").count()
        panel.locator("input").check()
        query.evaluate("""input=>{
          const clipboardData=new DataTransfer();
          clipboardData.setData('text/plain','Traceback\\nsecret-fixture-42 <script>\\nGroq tool_use_failed /spec/schema_version')
          input.dispatchEvent(new ClipboardEvent('paste',{clipboardData,bubbles:true,cancelable:true}))
        }""")
        panel.locator("a[href='/errors/#ui01']").wait_for()
        assert "secret-fixture-42" in panel.locator("textarea").input_value()
        assert "secret-fixture-42" not in panel.inner_text()
        page.keyboard.press("Escape")
        page.wait_for_function(
            "!document.querySelector('site-search dialog').open && !document.querySelector('.lookup textarea').value"
        )
        assert not panel.locator("textarea").input_value()
        assert "secret-fixture-42" not in str(requests) + page.url + page.evaluate(
            "JSON.stringify([localStorage,sessionStorage])"
        )
        assert not errors, errors
        print(width, "search checks passed")
        page.close()
    for width in (320, 768, 1440):
        page = browser.new_page(
            viewport={"width": width, "height": 900},
            permissions=["clipboard-read", "clipboard-write"],
        )
        page.set_default_timeout(8000)
        for path in (
            "overview",
            "quickstart/langgraph",
            "threads",
            "generative-ui/custom-components",
            "debugging",
        ):
            page.goto(url.rstrip("/") + "/" + path + "/")
            page.locator("h1").first.wait_for()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                width,
                path,
            )
            if path == "generative-ui/custom-components":
                page.get_by_role(
                    "link", name=f"PyPI v{version}", exact=True
                ).first.wait_for()
            button = page.get_by_role("button", name="Copy page", exact=True)
            button.click()
            page.get_by_role("button", name="Copied", exact=True).wait_for()
            copied = page.evaluate("navigator.clipboard.readText()")
            assert "/" + path + "/" in copied and "import arvadio" in copied
        print(width, "guide layout and clipboard passed")
        page.close()
