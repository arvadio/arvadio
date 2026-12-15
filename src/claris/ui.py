"""Streamlit render functions. Workers never access session state."""

import hashlib
import json
import os
import re
import secrets
import sqlite3
import sys
from html import escape
from pathlib import Path

import streamlit as st
from langgraph.checkpoint.memory import InMemorySaver

from .appearance import STYLE, copy_action
from .engine import Manager, SubmissionError
from .feedback import storage_error
from .migration import HistoryConflict, import_sqlite, separate_profile, sync_history
from .store import ConversationUnavailable


@st.cache_resource(show_spinner=False)
def manager(app, path, _agent, _options):
    return Manager(_agent, path, **_options)


identity = st.components.v2.component(
    "claris_owner",
    js="""
export default function({setStateValue}) {
  try {
    let key = 'claris-owner:' + location.pathname;
    let token = localStorage.getItem(key);
    if(!token) {
      token = Array.from(crypto.getRandomValues(new Uint8Array(32)),
                         b=>b.toString(16).padStart(2,'0')).join('');
      localStorage.setItem(key,token);
    }
    setStateValue('token',token);
  } catch { setStateValue('token','session'); }
}
""",
)


def owner_id():
    if st.user.get("is_logged_in") and st.user.get("sub"):
        identity_key = "user:" + str(st.user.get("iss")) + ":" + st.user.sub
    else:
        token = "session"
        if st.context.headers.get("User-Agent"):
            widget = identity(key="identity", on_token_change=lambda: None)
            token = widget.token
            if not token:
                st.stop()
        if token == "session":
            token = st.session_state.setdefault("anonymous", secrets.token_hex(32))
            st.caption("Session only · Refreshing will lose access to this chat.")
        if not isinstance(token, str) or not re.fullmatch("[a-f0-9]{64}", token):
            st.stop()
        identity_key = "anonymous:" + token
    return hashlib.sha256(identity_key.encode()).hexdigest()


def sidebar(m, owner, tid, rows):
    store = m.store
    with st.sidebar:
        st.html('<div class="brand"><i class="mark"></i>Claris</div>')
        if st.button(
            "New chat",
            icon=":material/edit_square:",
            type="primary",
            width="stretch",
            shortcut="Ctrl+Shift+O",
        ):
            draft = next((r["id"] for r in rows if r["status"] == "new"), None)
            st.session_state.chat = draft or store.create(owner)
            st.session_state.pop("search", None)
            st.rerun()
        query = st.text_input(
            "Search chats",
            key="search",
            icon=":material/search:",
            placeholder="Search chats",
            label_visibility="collapsed",
            live=True,
        )
        matches = [
            item
            for item in rows
            if item["status"] != "new" and query.casefold() in item["title"].casefold()
        ]
        matches.sort(key=lambda item: not item.get("pinned"))
        if len(matches) > 50:
            page = st.number_input(
                "Conversation page", 1, (len(matches) + 49) // 50, key="page" + query
            )
            matches = matches[(page - 1) * 50 : page * 50]
        if not matches and query:
            st.caption("No matching chats")
        group = None
        for item in matches:
            heading = "Pinned" if item.get("pinned") else "Recent"
            if group != heading:
                st.caption(heading)
                group = heading
            name = item["title"]
            label = name[:30] + ("…" if len(name) > 30 else "")
            if item["status"] == "waiting":
                label += " · Waiting for human"
            if item["status"] == "running":
                label += " · Running"
            active = tid == item["id"]
            with st.container(
                horizontal=True,
                gap=None,
                vertical_alignment="center",
                key="current" if active else None,
            ):
                if st.button(
                    re.sub(r"([*_\[\]<>!])", r"\\\1", label),
                    key="select-" + item["id"],
                    width="stretch",
                    type="tertiary",
                    wrap=False,
                ):
                    st.session_state.chat = item["id"]
                    store.update(owner, item["id"])
                    st.rerun()
                if active:
                    with st.popover(
                        "Chat options",
                        icon=":material/more_horiz:",
                        type="tertiary",
                        key="options",
                    ):
                        st.text(name)
                        if st.button(
                            "Unpin chat" if item.get("pinned") else "Pin chat",
                            icon=":material/push_pin:",
                            type="tertiary",
                        ):
                            store.update(owner, tid, pinned=not item.get("pinned"))
                            st.rerun()
                        new_name = st.text_input(
                            "Title", name, max_chars=100, key="edit" + tid
                        )
                        if st.button(
                            "Rename", disabled=not new_name.strip(), width="stretch"
                        ):
                            store.update(
                                owner, tid, title=new_name.strip(), edited=True
                            )
                            st.rerun()
                        st.caption(
                            "Deleting removes this chat from the sidebar. Graph checkpoints remain."
                        )
                        confirm = st.checkbox("Confirm deletion", key="confirm" + tid)
                        if st.button(
                            "Delete chat",
                            disabled=not confirm or item["status"] == "running",
                            width="stretch",
                        ):
                            store.delete(owner, tid)
                            del st.session_state.chat
                            st.rerun()
        saver = getattr(m.agent, "checkpointer", None)
        if isinstance(saver, InMemorySaver):
            status = "In memory · Until restart"
        elif saver:
            status = type(saver).__name__
        else:
            status = (
                "Session history" if store.path == ":memory:" else "Local chat history"
            )
        st.html(f'<div class="source"><span></span>{escape(status)}</div>')


def questions(waiting, submit, execution, max_chars):
    st.subheader("Waiting for human input")
    answers = {}
    for interrupt in waiting:
        payload = interrupt.value
        key = execution + interrupt.id
        if isinstance(payload, str):
            st.text(payload[:8000])
        else:
            try:
                st.code(
                    json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False)[
                        :8000
                    ],
                    language="json",
                )
            except (ValueError, TypeError, RecursionError):
                st.error("The question must be JSON serializable.")
                return
        choices = payload.get("choices") if isinstance(payload, dict) else None
        if (
            isinstance(choices, list)
            and choices
            and len(choices) <= 50
            and all(isinstance(c, (str, int, float, bool)) for c in choices)
        ):
            index = st.radio(
                "Choose a response",
                range(len(choices)),
                index=None,
                format_func=lambda i, choices=choices: str(choices[i]),
                key=key,
            )
            if index is not None:
                answers[interrupt.id] = choices[index]
        else:
            raw = st.text_area("Your response", key=key, max_chars=max_chars)
            structured = st.checkbox(
                "Send as JSON",
                key="json" + key,
                value=isinstance(payload, dict) and payload.get("format") == "json",
            )
            if raw:
                try:
                    answers[interrupt.id] = json.loads(raw) if structured else raw
                except (ValueError, RecursionError):
                    st.warning("Enter valid JSON.")
    if st.button(
        "Submit response",
        type="primary",
        key="send" + execution,
        disabled=len(answers) != len(waiting),
    ):
        submit(answers=answers)


def timeline(row):
    events = row["events"]
    if row["status"] in ("completed", "running") and not any(
        e["type"] in ("tool", "agent", "progress") for e in events
    ):
        return
    if not events:
        return
    counts = []
    for kind in ("agent", "tool"):
        count = sum(e["type"] == kind for e in events)
        if count:
            counts.append(f"{count} {kind}" + ("s" if count != 1 else ""))
    with st.expander(
        " · ".join(counts) or "Activity",
        expanded=row["status"] == "running",
    ):
        parents = {}
        for e in events:
            parents[e["run_id"]] = e["label"]
            prefix = parents.get(e["parent_run_id"])
            st.text(
                (prefix + " › " if prefix else "") + e["label"] + " · " + e["status"]
            )
            for detail in e.get("details", []):
                st.code(detail, language=None)


def chat(m, owner, title, description, threads, suggestions):
    rows = m.store.summaries(owner)
    tid = st.session_state.get("chat")
    if tid is None:
        tid = rows[0]["id"] if rows else m.store.create(owner)
        st.session_state.chat = tid
    row, waiting, pending = m.view(owner, tid)
    if threads:
        sidebar(m, owner, tid, m.store.summaries(owner))
    if title != "Claris" or not threads:
        st.html(f'<div class="claris-bar">{escape(title)}</div>')
    if m.graph and not m.saved:
        st.warning(
            "No checkpointer. Each turn is independent. Approvals and recovery need a checkpointer."
        )

    if row["status"] == "new":
        greeting = escape(
            description
            if description and len(description) < 46
            else "What can I help with?"
        )
        st.html(f'<div class="claris-greeting"><i class="mark"></i>{greeting}</div>')
        if description and len(description) >= 46:
            st.html(f'<div class="claris-note">{escape(description)}</div>')
    window = "window" + tid
    size = st.session_state.get(window, 100)
    if len(row["history"]) > size and st.button("Show earlier messages"):
        size += 100
        st.session_state[window] = size
    for index, (role, message) in enumerate(row["history"][-size:]):
        if role == "user":
            st.html(f'<div class="claris-user">{escape(message)}</div>')
        else:
            st.markdown(message)
            copy_action(data=message, key=f"copy-{tid}-{index}")
    execution = row["execution"]

    def submit(**kwargs):
        try:
            m.submit(owner, tid, execution, **kwargs)
        except SubmissionError as exc:
            st.warning(str(exc))
            return
        st.rerun()

    if row["status"] == "running":
        if row.get("draft"):
            st.html(f'<div class="claris-user">{escape(row["draft"])}</div>')
        if not row.get("remote") and st.button(
            "Stop task", icon=":material/stop_circle:", type="tertiary", key="stop"
        ):
            m.cancel(owner, tid, execution)

        @st.fragment(run_every=0.25)
        def live():
            current = m.store.get(owner, tid)
            if current["status"] != "running":
                st.rerun()
            if not current["partial"]:
                st.caption(
                    "Continuing task…" if current.get("continuation") else "Thinking…"
                )
            timeline(current)
            if current["partial"]:
                st.markdown(current["partial"] + " ▍")

        live()
        return
    with st.container(key="activity"):
        timeline(row)
    if row["partial"]:
        st.caption("Partial response saved · Incomplete")
        st.markdown(row["partial"])
    if row["status"] in ("failed", "cancelled", "interrupted"):
        message = {
            "failed": "The reply couldn’t finish.",
            "cancelled": "You stopped this reply.",
            "interrupted": "The server stopped before the reply finished.",
        }[row["status"]]
        st.warning(message)
        if row.get("hint"):
            st.text(row["hint"])
        if not pending:
            st.caption(
                "There’s no saved step to resume. Review the messages above before sending another request."
            )
        if m.debug and row["error"]:
            with st.expander("Developer details"):
                st.code(row["error"])
    if waiting:
        questions(waiting, submit, execution, m.max_chars)
    elif pending:
        st.warning(
            "You can continue from the last saved step. If that step sent a message or changed a record, check it first to avoid doing it twice."
        )
        if st.button(
            "Continue" if row["status"] == "paused" else "Resume task",
            key="continue" + execution,
        ):
            submit()
    else:
        if (
            m.allow_regenerate
            and (not m.graph or row.get("replay"))
            and row["status"] == "completed"
            and st.button("Regenerate response", key="retry" + execution)
        ):
            submit(regenerate=True)

        def composer():
            return st.chat_input(
                "Ask anything", key="prompt" + tid + execution, max_chars=m.max_chars
            )

        if row["status"] == "new":
            with st.container(key="welcome"):
                prompt = composer()
            if suggestions:
                with st.container(
                    key="starters",
                    horizontal=True,
                    horizontal_alignment="center",
                    gap="small",
                ):
                    for index, suggestion in enumerate(suggestions):
                        icon = ["lightbulb", "edit_note", "code", "explore"][index]
                        if st.button(
                            suggestion, key=f"starter{index}", icon=f":material/{icon}:"
                        ):
                            submit(prompt=suggestion)
        else:
            prompt = composer()
        if prompt:
            submit(prompt=prompt)


def history_options(store, owner, title):
    st.title(title, anchor=False)
    st.subheader("Your earlier chats aren’t available in this window.")
    st.write(
        "Your saved chats haven’t been deleted. Claris keeps them private when it can’t recognize the browser or when several people use the same chat list."
    )
    port = st.get_option("server.port")
    st.write(
        "To see your earlier chats, use the browser profile and address you used before. A private window, cleared site data or a different port can change which chats appear."
    )
    if (st.context.url or "").startswith(("http://127.0.0.1:", "http://localhost:")):
        other = "localhost" if "127.0.0.1" in st.context.url else "127.0.0.1"
        alternate = f"http://{other}:{port}"
        st.link_button(f"Try {alternate}", alternate)
    st.divider()
    st.write(
        "You can also chat here with a separate history. This won’t copy, move or erase anyone’s conversations."
    )
    if st.button("Continue with separate chats", type="primary"):
        separate_profile(store, owner)
        st.session_state.pop("chat", None)
        st.session_state.import_done = owner
        st.rerun()


def render(agent, title, description, threads, storage, personal, suggestions, options):
    st.set_page_config(
        page_title=title,
        page_icon=":material/auto_awesome:",
        initial_sidebar_state="auto",
    )
    st.html(STYLE)
    app = str(Path(sys.modules["__main__"].__file__).resolve())
    saver = getattr(agent, "checkpointer", None)
    path = str(
        storage
        or (
            Path(".claris")
            / (hashlib.sha256(app.encode()).hexdigest()[:16] + ".sqlite")
            if saver and not isinstance(saver, InMemorySaver)
            else ":memory:"
        )
    )
    try:
        owner = owner_id()
        m = manager(app, path, agent, options)
        legacy = os.getenv("CLARIS_IMPORT_SQLITE") == "1"
        if st.session_state.get("active_owner") != owner:
            st.session_state.pop("chat", None)
            st.session_state.active_owner = owner
        if (personal or legacy) and st.session_state.get("import_done") != owner:
            if (
                st.get_option("server.address") != "127.0.0.1"
                or os.getenv("CLARIS_PRIVATE") != "1"
            ):
                st.error(
                    "To load your personal chats, turn off network sharing in claris.toml and run Claris locally. For a shared app, remove db from claris.serve()."
                )
                return
            try:
                count = (import_sqlite if legacy else sync_history)(m, owner)
            except HistoryConflict:
                if not m.store.summaries(owner):
                    history_options(m.store, owner, title)
                    return
                count = 0
                st.toast("Showing only chats saved for this browser.")
            except (NotImplementedError, AttributeError, ValueError, TypeError):
                st.error(
                    "Your database doesn’t support listing earlier chats. Remove db from claris.serve() to keep using the graph with its existing database."
                )
                return
            st.session_state.import_done = owner
            if count:
                st.toast(f"Restored {count} conversations")
        chat(m, owner, title, description, threads, suggestions)
    except ConversationUnavailable:
        st.error(
            "This chat is no longer available in this window. It may have been deleted in another tab."
        )
        if st.button("Back to chats"):
            st.session_state.pop("chat", None)
            st.rerun()
    except (sqlite3.Error, OSError) as exc:
        st.error(storage_error(exc))
        if st.button("Try again"):
            st.rerun()
    except ValueError:
        st.error(
            "Claris couldn’t open this chat. Check that the graph and its saved messages use the same format."
        )
    except Exception as exc:  # noqa: BLE001 - isolate framework and user errors
        st.error(
            "Could not load this conversation. Verify the graph and its checkpointer."
        )
        if options["debug"]:
            st.code(type(exc).__name__)
