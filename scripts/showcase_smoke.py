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
        for i, button in enumerate(page.locator(".switch button").all()):
            button.click()
            demo = page.locator(".demo:visible")
            for j, msg in enumerate(demo.locator(".options button").all()):
                msg.click()
                assert demo.locator(".ask:visible").inner_text() == msg.inner_text()
                if i == 1 and j == 0:
                    for action, result in [
                        ("Approve $12", "Approved"),
                        ("Decline", "Declined"),
                    ]:
                        msg.click()
                        demo.get_by_text(action, exact=True).click()
                        assert result in demo.locator("output").inner_text()
                if i == 2 and j == 0:
                    demo.locator("input").press("End")
                    assert "$500 / month" in demo.locator("output").inner_text()
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        for name in ["Order tracking", "Customer support", "Finance"]:
            page.get_by_role("tab", name=name, exact=True).click()
            page.locator("[role=tabpanel]:visible img").last.wait_for()
        print(w, "passed")
        page.close()
