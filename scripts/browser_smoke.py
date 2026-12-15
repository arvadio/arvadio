"""Exercise a running minimal example with a local Chromium installation."""

import shutil
import sys

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:3000"
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page()
    page.goto(url)
    page.get_by_text("New chat", exact=True).wait_for()
    assert page.title() == "Claris"
    assert (
        page.locator('[data-testid="stApp"]').evaluate(
            "e => getComputedStyle(e).backgroundColor"
        )
        == "rgb(33, 33, 33)"
    )
    prompt = "A long enough message to refresh during token streaming"
    page.locator("textarea").last.fill(prompt)
    page.locator("textarea").last.press("Enter")
    page.get_by_text("▍", exact=False).first.wait_for()
    page.reload()
    reply = "Turn 1 · You said " + prompt
    page.get_by_text(reply, exact=True).first.wait_for()
    assert page.locator("body").inner_text().count(reply) == 1
    assert "Completed" not in page.locator("body").inner_text()
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    page.get_by_role("button", name="Copy response").first.click()
    assert page.evaluate("navigator.clipboard.readText()") == reply
    page.get_by_text("New chat", exact=True).click()
    page.get_by_text("Send a message to try streaming chat.", exact=False).wait_for()
    page.locator("textarea").last.fill("another")
    page.locator("textarea").last.press("Enter")
    page.get_by_text("Turn 1 · You said another", exact=True).first.wait_for()
    page.get_by_role("button", name="A long enough").first.click()
    page.get_by_text(reply, exact=True).first.wait_for()
    for width in (1280, 768, 390):
        page.set_viewport_size({"width": width, "height": 800})
        page.wait_for_timeout(400)
        assert "Streamlit" not in page.locator("body").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
    other = browser.new_page()
    other.goto(url)
    other.get_by_text("New chat", exact=True).wait_for()
    assert prompt not in other.locator("body").inner_text()
    browser.close()
print("Streaming, refresh, switching, browser isolation and layouts passed.")
