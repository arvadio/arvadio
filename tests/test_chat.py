import time
from pathlib import Path

from streamlit.testing.v1 import AppTest


def app(example):
    a = AppTest.from_file(
        str(Path("examples").resolve() / (example + ".py")), default_timeout=8
    ).run()
    assert not a.exception and not a.error
    return a


def settle(a):
    for _ in range(80):
        if not any(b.label == "Stop task" for b in a.button):
            break
        time.sleep(0.05)
        a.run()
    assert not a.exception and not a.error
    return a


def click(a, label):
    next(b for b in a.button if b.label == label).click().run()
    settle(a)


def send(a, prompt):
    a.chat_input[0].set_value(prompt).run()
    settle(a)


def test_threads():
    a = app("minimal")
    first = a.session_state.chat
    send(a, "first")
    send(a, "again")
    assert [x.value for x in a.markdown] == [
        "Turn 1 · You said first",
        "Turn 2 · You said again",
    ]
    click(a, "New chat")
    assert a.session_state.chat != first
    send(a, "second")
    assert a.markdown[0].value == "Turn 1 · You said second"
    click(a, "first")
    assert a.session_state.chat == first and len(a.markdown) == 2
    a.text_input(key="edit" + first).set_value("Edited").run()
    click(a, "Rename")
    a.text_input[0].set_value("Edited").run()
    assert "second" not in [b.label for b in a.button]
    a.checkbox(key="confirm" + first).check().run()
    click(a, "Delete chat")
    assert a.session_state.chat != first


def test_approval():
    a = app("approval")
    tid = a.session_state.chat
    send(a, "Review")
    assert not a.chat_input and "Publish" in a.code[0].value
    a.radio[0].set_value(0).run()
    click(a, "Submit response")
    a.text_area[0].set_value('{"edition":2}').run()
    click(a, "Submit response")
    assert a.session_state.chat == tid
    assert a.markdown[0].value == "Approve · {'edition': 2}"


def test_callable_chat():
    a = app("callable_chat")
    send(a, "hello")
    click(a, "Regenerate response")
    assert [m.value for m in a.markdown] == ["5 characters"]


def test_custom_state_ui():
    a = app("custom_state")
    send(a, "an invoice")
    assert a.markdown[0].value == "Billing"


def test_pin_and_suggestion():
    a = app("minimal")
    click(a, "Brainstorm ideas")
    assert a.markdown[0].value.endswith("Brainstorm ideas")
    click(a, "Pin chat")
    assert any(b.label == "Unpin chat" for b in a.button)
    click(a, "New chat")
    click(a, "New chat")
    assert sum(b.label == "Brainstorm ideas" for b in a.sidebar.button) == 1
