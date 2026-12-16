"""Exercise the project previews on a built docs site. Pass the site URL as argv[1]."""

import shutil
import sys

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=shutil.which("chromium"))
    for w in (1280, 390, 320):
        page = b.new_page(viewport={"width": w, "height": 960})
        page.set_default_timeout(4000)
        page.goto(sys.argv[1])
        page.wait_for_load_state("networkidle")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), w
        demo = page.locator(".demo:visible")
        for i, button in enumerate(page.locator(".switch button").all()):
            button.click()
            reset = demo.locator(".reset")
            prompts = demo.locator(".options button")
            assert prompts.count() == 4
            for j in (1, 2, 3, 0):
                prompts.nth(j).click()
                assert demo.locator(".turn:last-child").get_attribute("data-id") == str(
                    j
                )
                assert demo.locator(".turn:last-child .ask").is_visible()
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            reset.click()
            assert demo.locator(".turn:visible").count() == 1
            if i < 2:
                for k, result in enumerate(
                    ("9 am", "2 – 5 pm") if i == 0 else ("Refund submitted", "Canceled")
                ):
                    prompts.nth(2).click()
                    prompts.nth(1).click()
                    choices = demo.locator(".choices button")
                    choices.nth(k).click()
                    assert result in demo.locator("output").inner_text()
                    assert choices.first.is_disabled()
                    if i == 0:
                        prompts.first.click()
                        assert result in demo.locator(".turn:last-child p").inner_text()
                    reset.click()
                    assert choices.first.is_enabled()
                if i == 0:
                    demo.locator("summary").click()
                    assert demo.locator("details").evaluate("el => el.open")
                    reset.click()
                    assert "Thursday" in demo.locator(".turn:visible p").inner_text()
            else:
                term = demo.get_by_label("Loan term in months")
                deposit = demo.get_by_label("Down payment in dollars")
                assert "$531.85" in demo.locator(".turn:last-child output").inner_text()
                term.press("End")
                assert "$365.06" in demo.locator(".turn:last-child output").inner_text()
                prompts.nth(1).click()
                deposit.press("End")
                assert "$265.92" in demo.locator(".turn:last-child output").inner_text()
                reset.click()
                assert term.input_value() == "24"
        for name in ["Incident response", "Recruiting", "Trip planning"]:
            page.get_by_role("tab", name=name, exact=True).click()
            poster = page.locator("figure.recording:visible img")
            play = page.locator("button[data-film]:visible")
            for suffix in (".png", ".gif", ".png"):
                if not poster.get_attribute("src").endswith(suffix):
                    play.click()
                assert poster.get_attribute("src").endswith(suffix)
                poster.evaluate("img => img.decode()")
                assert poster.evaluate("img => img.naturalWidth") == 1050
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        print(w, "passed")
        page.close()
