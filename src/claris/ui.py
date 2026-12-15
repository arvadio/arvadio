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
from .migration import import_sqlite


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


def sidebar(store, owner, tid, rows):
    with st.sidebar:
        st.html('<div class="claris-brand">Claris</div>')
        if st.button(
            "New chat", icon=":material/edit_square:", type="primary", width="stretch"
        ):
            st.session_state.chat = store.create(owner)
            st.rerun()
        query = st.text_input(
            "Search conversations",
            placeholder="Search conversations",
            label_visibility="collapsed",
        )
        st.caption("Chats")
        matches = [
            item for item in rows if query.casefold() in item["title"].casefold()
        ]
        if len(matches) > 50:
            page = st.number_input(
                "Conversation page", 1, (len(matches) + 49) // 50, key="page" + query
            )
            matches = matches[(page - 1) * 50 : page * 50]
        for item in matches:
            name = item["title"]
            if item["status"] == "new" or query.casefold() not in name.casefold():
                continue
            label = name[:32] + ("…" if len(name) > 32 else "")
            if item["status"] == "waiting":
                label += " · Waiting for human"
            if item["status"] == "running":
                label += " · Running"
            if st.button(
                re.sub(r"([*_\[\]<>!])", r"\\\1", label),
                key=item["id"],
                help=name,
                width="stretch",
                type="secondary" if tid == item["id"] else "tertiary",
            ):
                st.session_state.chat = item["id"]
                store.update(owner, item["id"])
                st.rerun()
        with st.expander("Manage chat"):
            name = st.text_input(
                "Title", store.get(owner, tid)["title"], max_chars=100, key="edit" + tid
            )
            if st.button("Rename", disabled=not name.strip()):
                store.update(owner, tid, title=name.strip(), edited=True)
                st.rerun()
            st.caption("Removing this chat leaves graph checkpoints in place.")
            if st.button(
                "Delete chat",
                disabled=not st.checkbox("Confirm deletion", key="confirm" + tid),
            ):
                store.delete(owner, tid)
                del st.session_state.chat
                st.rerun()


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


def chat(m, owner, title, description, threads):
    rows = m.store.summaries(owner)
    tid = st.session_state.get("chat")
    if tid is None:
        tid = rows[0]["id"] if rows else m.store.create(owner)
        st.session_state.chat = tid
    row, waiting, pending = m.view(owner, tid)
    if threads:
        sidebar(m.store, owner, tid, m.store.summaries(owner))
    st.html(f'<div class="claris-bar">{escape(title)}</div>')
    if m.graph and not m.saved:
        st.warning(
            "No checkpointer. Each turn is independent. Approvals and recovery need a checkpointer."
        )
    elif threads and isinstance(getattr(m.agent, "checkpointer", None), InMemorySaver):
        st.sidebar.caption("In memory · Saved until restart")
    if row["status"] == "new":
        greeting = escape(
            description
            if description and len(description) < 46
            else "What can I help with?"
        )
        st.html(f'<div class="claris-greeting">{greeting}</div>')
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
        if not row.get("remote") and st.button("Stop task"):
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
        st.warning(
            "Execution "
            + row["status"]
            + ". Check the history above for saved messages. "
            + ("" if pending else "Safe resume is unavailable.")
        )
        if row.get("hint"):
            st.text(row["hint"])
        if m.debug and row["error"]:
            with st.expander("Developer details"):
                st.code(row["error"])
    if waiting:
        questions(waiting, submit, execution, m.max_chars)
    elif pending:
        st.warning("Ready to resume. The pending node can repeat side effects.")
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
        else:
            prompt = composer()
        if prompt:
            submit(prompt=prompt)


def render(agent, title, description, threads, storage, options):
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
        if os.getenv("CLARIS_IMPORT_SQLITE") == "1" and not st.session_state.get(
            "import_done"
        ):
            try:
                count = import_sqlite(m, owner)
            except (ValueError, PermissionError, sqlite3.Error):
                st.error(
                    "Import requires a private SQLite index and a synchronous SqliteSaver connected with check_same_thread=False."
                )
                return
            st.session_state.import_done = True
            if count:
                st.toast(f"Restored {count} chats from SQLite")
        chat(m, owner, title, description, threads)
    except (PermissionError, ValueError):
        st.error(
            "Could not access the conversation. Check the storage configuration and account."
        )
    except (sqlite3.Error, OSError):
        st.error("Storage unavailable. Check the database path and write permissions.")
    except Exception as exc:  # noqa: BLE001 - isolate framework and user errors
        st.error(
            "Could not load this conversation. Verify the graph and its checkpointer."
        )
        if options["debug"]:
            st.code(type(exc).__name__)
