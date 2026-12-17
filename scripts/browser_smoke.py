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
    # Lose every SSE connection. Only snapshot reads may recover the turn.
    runs, outages = [], []

    def interrupt(route):
        outages.append(route.request.url)
        route.abort()

    p.route("**/api/events?*", interrupt)
    p.on(
        "request",
        lambda req: runs.append(req.url) if req.url.endswith("/api/run") else None,
    )
    p.get_by_role("button", name="New chat", exact=True).click()
    box.fill("Recover this answer")
    box.press("Enter")
    p.get_by_text("Turn 1 · You said Recover this answer", exact=True).wait_for(
        timeout=20000
    )
    assert len(runs) == 1 and len(outages) == 5, (runs, outages)
    p.unroute("**/api/events?*")
    admissions = []

    def drop_response(route):
        reply = route.fetch()
        assert reply.ok
        admissions.append(
            (route.request.headers["idempotency-key"], reply.json()["execution"])
        )
        route.abort()

    p.route("**/api/run", drop_response)
    p.get_by_role("button", name="New chat", exact=True).click()
    box.fill("Lost acknowledgment")
    box.press("Enter")
    p.get_by_text("Turn 1 · You said Lost acknowledgment", exact=True).wait_for()
    assert len(admissions) == 2 and len(set(admissions)) == 1, admissions
    p.unroute("**/api/run")
    for admitted in (False, True):
        attempts, executions = [], []

        def gateway(
            route, *, admitted=admitted, attempts=attempts, executions=executions
        ):
            attempts.append(
                (route.request.headers["idempotency-key"], route.request.post_data)
            )
            if admitted or len(attempts) > 1:
                reply = route.fetch()
                assert reply.ok
                executions.append(reply.json()["execution"])
            if len(attempts) == 1:
                route.fulfill(status=502, content_type="text/html", body="Bad Gateway")
            else:
                route.fulfill(response=reply)

        p.route("**/api/run", gateway)
        p.get_by_role("button", name="New chat", exact=True).click()
        prompt = f"Gateway reset admitted {admitted}"
        box.fill(prompt)
        box.press("Enter")
        p.get_by_text(f"Turn 1 · You said {prompt}", exact=True).wait_for()
        assert len(attempts) == 2 and len(set(attempts)) == 1
        assert len(executions) == 1 + int(admitted) and len(set(executions)) == 1, (
            admitted,
            executions,
        )
        p.unroute("**/api/run")
    b.close()
print("Streaming, refresh, attachment, switching, cancellation and widths passed.")
