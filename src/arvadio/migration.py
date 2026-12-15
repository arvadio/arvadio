"""Synchronize personal conversation metadata with an attached LangGraph saver."""

import json
import sqlite3
from time import time

from .adapters import loop_stream
from .store import Store, new_row


class HistoryConflict(PermissionError):
    """The index belongs to a different browser or contains several owners."""


def validate_db(agent, db):
    saver = getattr(agent, "checkpointer", None)
    if not saver:
        raise ValueError(
            "Compile the graph with a checkpointer before enabling database history."
        )
    if (
        db is saver
        or db is getattr(saver, "conn", None)
        or (isinstance(db, str) and db == "auto")
    ):
        return
    raise ValueError(
        "Pass the graph's attached saver, its connection, or db='auto'. Arvadio never opens a second graph database."
    )


def thread_ids(manager):
    """Use SQLite's indexed root IDs or a saver's public listing protocol."""
    saver = manager.agent.checkpointer
    conn = getattr(saver, "conn", None)
    if isinstance(conn, sqlite3.Connection):
        if not conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='checkpoints'"
        ).fetchone():
            return []
        return [
            row[0]
            for row in conn.execute("""SELECT thread_id FROM checkpoints WHERE checkpoint_ns=''
            GROUP BY thread_id ORDER BY MAX(rowid)""")
        ]
    entries = (
        loop_stream(manager.loop, saver.alist(None))
        if manager.loop is not None
        else saver.list(None)
    )
    latest = {}
    for entry in entries:
        config = entry.config.get("configurable", {})
        tid = config.get("thread_id")
        if not config.get("checkpoint_ns") and isinstance(tid, str) and tid:
            latest[tid] = max(latest.get(tid, ""), entry.checkpoint.get("ts", ""))
    return sorted(latest, key=latest.get)


def separate_profile(store, owner):
    """Record a separate, empty sidebar. Never change an existing owner."""
    with store.lock, store.db:
        store.db.execute(
            "CREATE TABLE IF NOT EXISTS separate_profiles(owner TEXT PRIMARY KEY)"
        )
        store.db.execute("INSERT OR IGNORE INTO separate_profiles VALUES(?)", (owner,))


def sync_history(manager, owner, *, discover=None):
    store = manager.store
    if not isinstance(store, Store):
        raise TypeError("Personal history requires a SQLite metadata index.")
    with store.lock, store.db:
        store.db.execute(
            "CREATE TABLE IF NOT EXISTS personal_import(id INTEGER PRIMARY KEY,owner TEXT)"
        )
        store.db.execute(
            "CREATE TABLE IF NOT EXISTS separate_profiles(owner TEXT PRIMARY KEY)"
        )
        store.db.execute("BEGIN IMMEDIATE")
        if store.db.execute(
            "SELECT 1 FROM separate_profiles WHERE owner=?", (owner,)
        ).fetchone():
            return 0  # This profile only lists its own Arvadio conversations.
        store.db.execute("INSERT OR IGNORE INTO personal_import VALUES(1,?)", (owner,))
        if (
            store.db.execute("SELECT owner FROM personal_import WHERE id=1").fetchone()[
                0
            ]
            != owner
        ):
            raise HistoryConflict("History belongs to another browser.")
        if store.db.execute(
            "SELECT 1 FROM chats WHERE owner<>? AND owner NOT IN (SELECT owner FROM separate_profiles) LIMIT 1",
            (owner,),
        ).fetchone():
            raise HistoryConflict("Personal history is disabled for a shared index.")
        known = {
            item[0]
            for item in store.db.execute(
                "SELECT id FROM chats UNION SELECT id FROM hidden_threads"
            )
        }
    # Never hold a database write transaction while waiting on a remote saver.
    count = 0
    for tid in discover() if discover is not None else thread_ids(manager):
        if not isinstance(tid, str):
            raise TypeError("Thread IDs must be strings.")
        if not tid or tid in known:
            continue
        known.add(tid)
        snap = manager.state(tid)
        history = manager.messages(snap.values or {})
        if not history and not snap.interrupts:
            continue
        title = next(
            (text[:100] for role, text in history if role == "user"), "New Chat"
        )
        row = new_row(tid)
        row.update(
            title=title,
            titled=True,
            status="waiting"
            if snap.interrupts
            else "paused"
            if snap.next
            else "completed",
        )
        with store.lock, store.db:
            inserted = store.db.execute(
                """INSERT OR IGNORE INTO chats
                SELECT ?,?,?,? WHERE NOT EXISTS (SELECT 1 FROM hidden_threads WHERE id=?)
                AND NOT EXISTS (SELECT 1 FROM chats WHERE id=?)""",
                (owner, tid, time(), json.dumps(row), tid, tid),
            )
            count += inserted.rowcount
    return count


def import_sqlite(manager, owner):
    """Compatibility path for the original private import command."""
    if not isinstance(
        getattr(manager.agent.checkpointer, "conn", None), sqlite3.Connection
    ):
        raise TypeError("Expected a synchronous SQLite checkpointer.")
    return sync_history(manager, owner)
