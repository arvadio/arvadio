"""Browser contract for the interactive fixture. Start it on port 3030."""

import shutil
import sys

from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page(viewport={"width": 390, "height": 800})
    page.set_default_timeout(12000)
    requests = []
    actions = []

    def capture(request):
        if request.url.endswith("/api/run") and request.post_data_json.get("action"):
            actions.append(request.post_data_json["action"]["payload"])

    page.on("request", capture)
    errors = []
    page.on(
        "request",
        lambda r: requests.append(r.url) if r.url.endswith("/api/run") else None,
    )
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:3030/")
    page.get_by_text("Loan calculator", exact=True).first.click()
    page.get_by_text("$1,000.00", exact=True).wait_for()
    with page.expect_response(lambda r: "/api/ui?" in r.url and r.status == 200):
        page.get_by_label("Years").fill("2")
    page.reload()
    page.get_by_text("$500.00", exact=True).wait_for()
    assert len(requests) == 1
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    def send(prompt):
        box = page.get_by_role("textbox", name="Message")
        box.fill(prompt)
        box.press("Enter")

    send("Investment calculator")
    slider = page.get_by_role("slider", name="Annual rate (%)")
    slider.press("ArrowRight")
    page.get_by_text("1,790.8477 USD").wait_for()
    assert len(requests) == 2
    send("Sales dashboard")
    page.get_by_label("Filter rows").fill("never-matches")
    page.get_by_text("No matching rows.", exact=False).wait_for()
    page.get_by_label("Filter rows").fill("Feb")
    page.get_by_text("Download 1 rows").wait_for()
    assert len(requests) == 3
    send("Visit form")
    page.get_by_label("City").fill("Pune")
    toggle = page.get_by_label("Add visitor access instructions")
    toggle.check()
    details = page.get_by_label("Access instructions", exact=True)
    details.fill("draft-only")
    toggle.uncheck()
    assert not details.count()
    page.get_by_role("button", name="Send to assistant").click()
    review = page.get_by_role("dialog", name="Review values")
    review.get_by_text("Pune", exact=True).wait_for()
    assert "draft-only" not in review.inner_text()
    review.get_by_role("button", name="Cancel").click()
    assert len(requests) == 4
    page.get_by_role("button", name="Send to assistant").click()
    review.get_by_role("button", name="Confirm and send").click()
    page.get_by_text("Received your request for Pune.").wait_for()
    assert len(requests) == 5
    send("motion simulation")
    page.get_by_role("button", name="Play motion").click()
    frame = page.locator('iframe[title="Motion study"]')
    assert frame.get_attribute("sandbox") == ""
    page.get_by_role("button", name="Stop preview").click()
    assert not frame.count()
    assert len(requests) == 6
    assert actions == [{"city": "Pune", "period": "Morning", "access": False}], actions
    for kind in ("histogram", "heatmap", "candlestick"):
        send(kind + " chart")
        page.get_by_role("img", name=kind.title() + " example").locator(
            "svg path"
        ).first.wait_for(state="attached")
        chart = page.get_by_role("img", name=kind.title() + " example")
        values = chart.locator("..").get_by_text("Chart values", exact=True)
        values.click()
        assert chart.locator("..").get_by_role("columnheader").count() >= 2
    send("custom workshop")
    run = page.get_by_role("button", name="Run preview")
    run.click()
    preview = page.frame_locator('iframe[title="Workshop planner"]')
    assert preview.locator("output").inner_text() == "$620"
    preview.locator("input").press("ArrowRight")
    assert preview.locator("output").inner_text() == "$645"
    page.get_by_role("button", name="Restart", exact=True).click()
    preview.get_by_text("$620", exact=True).wait_for()
    page.get_by_role("button", name="Stop preview").click()
    page.get_by_text("View source", exact=True).click()
    source = page.get_by_label("Preview source")
    original = source.input_value()
    source.fill("")
    assert run.is_disabled()
    source.fill("<output>Local draft</output>")
    assert not page.locator("iframe").count()
    run.click()
    preview.get_by_text("Local draft").wait_for()
    source.fill("<output>Second draft</output>")
    assert not page.locator("iframe").count()
    page.get_by_role("button", name="Reset source").click()
    assert source.input_value() == original
    with page.expect_download() as result:
        page.get_by_role("button", name="Download text").click()
    assert result.value.path().read_text() == original
    page.reload()
    run.wait_for()
    assert not page.locator("iframe").count()
    assert not errors, errors
    print(
        "Verified local calculations, reload, keyboard control, filtering, confirmed form and motion preview."
    )
    page.get_by_text("View source", exact=True).click()
    source.fill("<script>throw Error('Synthetic preview error')</script>")
    run.click()
    page.get_by_text("Preview script failed", exact=False).wait_for()
    page.get_by_role("button", name="Stop preview").click()
    assert not page.locator("iframe").count()
    assert all("Synthetic preview error" in error for error in errors), errors
    assert len(requests) == 10
    browser.close()
