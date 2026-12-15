"""Run against examples/minimal.py with Chromium installed."""

import shutil
import sys

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:3011/"
with sync_playwright() as pl:
    b = pl.chromium.launch(executable_path=shutil.which("chromium"))
    p = b.new_page()
    p.on("pageerror", lambda exc: print(str(exc)))
    p.set_default_timeout(10000)
    p.goto(url)
    box = p.get_by_role("textbox", name="Message")
    prompt = "Test a reply with a long message for streaming"
    box.fill(prompt)
    box.press("Enter")
    p.get_by_role("button", name="Stop generating").wait_for()
    p.locator(".prose").first.wait_for()
    p.reload()
    p.get_by_text("Turn 1 · You said " + prompt, exact=True).wait_for()
    p.get_by_role("button", name="New chat", exact=True).click()
    with p.expect_file_chooser() as file:
        p.get_by_role("button", name="Attach text file").click()
    file.value.set_files(
        {"name": "notes.txt", "mimeType": "text/plain", "buffer": b"hello from file"}
    )
    p.get_by_text("notes.txt", exact=True).wait_for()
    box.fill("Read this file")
    box.press("Enter")
    p.locator(".reply").get_by_text("hello from file", exact=False).wait_for()
    p.get_by_role("button", name=prompt, exact=True).click()
    p.get_by_text("Turn 1 · You said " + prompt, exact=True).wait_for()
    box.fill("A slow message, please wait for the test to press stop")
    box.press("Enter")
    p.get_by_role("button", name="Stop generating").click()
    p.get_by_text("Response stopped").wait_for()
    for width in (390, 768, 1280):
        p.set_viewport_size({"width": width, "height": 800})
        assert p.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
    b.close()
print("Streaming, refresh, attachment, switching, cancellation and widths passed.")
