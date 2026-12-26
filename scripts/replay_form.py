"""Replay an actual local-model response through LangChain, FastAPI and Chromium."""

import json
import shutil
import socket
import sys
import time
from pathlib import Path
from threading import Thread

import uvicorn
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from playwright.sync_api import sync_playwright

import arvadio


def run(record, extended, *, captured=False):
    table = record["expected"] == "table"
    chart = record["expected"] == "chart"
    assert (
        record["actual"] == ("table" if captured else "invalid")
        if table
        else record["expected"] in ("chart", "form")
        and record["actual"] == record["expected"]
    )
    call = json.loads(record["raw"].split("<tool_call>")[1].split("</tool_call>")[0])
    received = []

    class Replay(BaseChatModel):
        @property
        def _llm_type(self):
            return "recorded-tool-call"

        def bind_tools(self, tools, **kwargs):
            return self.bind(tools=tools, **kwargs)

        def _generate(self, messages, stop=None, run_manager=None, **kwargs):
            prompt = messages[-1].text
            if prompt == record["prompt"]:
                assert call["name"] in [t["function"]["name"] for t in kwargs["tools"]]
                reply = AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": call["name"],
                            "args": call["arguments"],
                            "id": "replay",
                        }
                    ],
                )
            else:
                assert prompt.startswith("Submitted form ")
                received.append(json.loads(prompt.split(": ", 1)[1]))
                reply = AIMessage(content="Recorded once")
            return ChatResult(generations=[ChatGeneration(message=reply)])

    app = arvadio.create_app(
        Replay(),
        generative_ui=arvadio.Display(
            mode="components",
            tool_schema="simple",
            drop_table_chart_hints=table and not captured,
        ),
        storage=":memory:",
    )
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.05)
            assert server.started
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
                page = browser.new_page()
                page.set_default_timeout(10000)
                page.goto(f"http://127.0.0.1:{sock.getsockname()[1]}/")
                box = page.get_by_role("textbox", name="Message")
                box.fill(record["prompt"])
                box.press("Enter")
                send = page.get_by_role("button", name="Send to assistant")
                if chart:
                    summary = page.get_by_text("Chart values", exact=True)
                    summary.wait_for()
                    page.locator('[role="img"] svg path').first.wait_for(
                        state="attached"
                    )
                    summary.focus()
                    page.keyboard.press("Enter")
                    table_view = page.get_by_role("table")
                    table_view.wait_for()
                    if captured:
                        args = call["arguments"]
                        expected_cells = [
                            str(row[key])
                            for row in args["data"]
                            for key in (args["xKey"], args["yKey"])
                        ]
                    else:
                        expected_cells = ["North", "0", "South", "51"]
                    assert (
                        table_view.locator("tbody td").all_text_contents()
                        == expected_cells
                    )
                    page.set_viewport_size({"width": 360, "height": 760})
                    assert page.evaluate(
                        "document.documentElement.scrollWidth<=window.innerWidth"
                    )
                    page.keyboard.press("Enter")
                    table_view.wait_for(state="hidden")
                    assert not received
                    print(
                        "Verified keyboard disclosure and branch values at mobile width"
                    )
                    browser.close()
                    return
                if table:
                    grid = page.get_by_role("table")
                    grid.wait_for()
                    expected_rows = call["arguments"]["data"]
                    rows = grid.locator("tbody tr")
                    assert rows.count() == (len(expected_rows) if captured else 2)
                    for index, row in enumerate(expected_rows):
                        assert rows.nth(index).locator(
                            "td"
                        ).all_text_contents() == list(map(str, row.values()))
                    if captured:
                        search = page.get_by_role("searchbox", name="Filter rows")
                        search.fill("absent-381")
                        page.get_by_text("No matching rows.", exact=False).wait_for()
                        search.fill("")
                        assert rows.count() == len(expected_rows)
                        assert not received
                        return
                    header = grid.get_by_role("button", name="confirmed", exact=True)
                    header.click()
                    header.click()
                    assert "South" in rows.first.inner_text()
                    box = page.get_by_role("searchbox", name="Filter rows")
                    box.fill("north")
                    assert rows.count() == 1 and "North" in rows.first.inner_text()
                    box.fill("absent")
                    page.get_by_text("No matching rows.", exact=False).wait_for()
                    box.fill("")
                    assert rows.count() == 2
                    assert not received
                    print(
                        "Verified corrected table, sort and filter",
                        record["trial"],
                        flush=True,
                    )
                    browser.close()
                    return
                if extended:
                    expected = {}
                    for i, field in enumerate(call["arguments"]["fields"]):
                        control = page.get_by_label(field["label"], exact=True)
                        kind = field["type"]
                        assert control.evaluate("el=>el.type") == (
                            "text" if kind == "input" else kind
                        )
                        assert control.evaluate("el=>el.required") == field.get(
                            "required", False
                        )
                        if field.get("required"):
                            send.click()
                            assert not control.evaluate("el=>el.checkValidity()")
                            assert not received
                        value = {
                            "checkbox": True,
                            "date": "2027-05-11",
                            "input": "Sample",
                            "number": 7,
                        }[kind]
                        if kind == "checkbox":
                            control.check()
                        else:
                            control.fill(str(value))
                        expected[f"field{i}"] = value
                    dialog = page.get_by_role("dialog", name="Review values")
                    send.click()
                    dialog.get_by_role("button", name="Cancel").click()
                    assert not received
                    send.click()
                    dialog.get_by_role("button", name="Confirm and send").click()
                    page.get_by_text("Recorded once", exact=True).wait_for()
                    assert received == [expected], (record["trial"], received)
                    print(
                        "Verified recorded controls and one confirmation",
                        record["trial"],
                        flush=True,
                    )
                    browser.close()
                    return
                send.click()
                city = page.get_by_label("City", exact=True)
                assert not city.evaluate("(el)=>el.checkValidity()")
                assert not received
                city.fill("Pune")
                date = page.get_by_label("Delivery Date", exact=True)
                date_type = date.get_attribute("type")
                send.click()
                dialog = page.get_by_role("dialog", name="Review values")
                dialog.get_by_role("button", name="Cancel").click()
                assert not received
                send.click()
                dialog.get_by_role("button", name="Confirm and send").click()
                page.get_by_text("Recorded once", exact=True).wait_for()
                assert received == [{"field0": "Pune", "field1": ""}]
                print(
                    json.dumps(
                        {
                            "confirmed": len(received),
                            "required_city": True,
                            "optional_date": True,
                            "date_control": date_type,
                        }
                    )
                )
                browser.close()
                assert date_type == "date", "Expected a date picker for delivery date"
        finally:
            server.should_exit = True
            thread.join(5)


if __name__ == "__main__":
    rows = list(map(json.loads, Path(sys.argv[1]).read_text().splitlines()))
    if "--captured" in sys.argv:
        assert len(rows) == 100 and [r["trial"] for r in rows] == list(range(100))
        valid = [
            r
            for r in rows
            if r["actual"] == r["expected"]
            and r["expected"] in ("chart", "table", "form")
        ]
        failed = []
        for row in valid:
            try:
                run(row, True, captured=True)
            except Exception as exc:  # noqa: BLE001 - report all failures before exiting
                failed.append(row["trial"])
                print(
                    "FAIL", row["trial"], type(exc).__name__, str(exc)[:240], flush=True
                )
            else:
                print("PASS", row["trial"], row["expected"], flush=True)
        print("eligible", len(valid), "failed", failed, flush=True)
        assert valid and not failed
    elif "--required-number" in sys.argv:
        (record,) = rows
        assert record["trial"] == 43 and record["expected"] == "form"
        assert '"type": "number", "required": true' in record["raw"]
        run(record, True, captured=True)
    elif "--branch-chart" in sys.argv:
        assert rows[0]["trial"] == 1 and rows[0]["expected"] == "chart"
        assert "North 0, South 51" in rows[0]["history"][0]["content"]
        run(rows[0], True)
    elif "--tables" in sys.argv:
        for index in [2, 27, 47]:
            assert rows[index]["trial"] == index and rows[index]["expected"] == "table"
            run(rows[index], True)
    elif "--extended" in sys.argv:
        forms = [row for row in rows if row["actual"] == "form"]
        assert len(forms) == 10
        for row in forms:
            run(row, True)
    else:
        run(rows[3], False)
