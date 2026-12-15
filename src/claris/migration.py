"""One-time metadata import for a personal, local LangGraph SQLite database."""

import json
import sqlite3
from time import time

from .store import Store, new_row


def import_sqlite(manager, owner):
    saver = getattr(manager.agent, "checkpointer", None)
    conn = getattr(saver, "conn", None)
    store = manager.store
    if (
        not isinstance(conn, sqlite3.Connection)
        or not isinstance(store, Store)
        or store.path == ":memory:"
    ):
        raise ValueError(
            "Import needs a synchronous SQLite graph saver and a persistent SQLite index."
        )
    with store.lock, store.db:
        store.db.execute(
            "CREATE TABLE IF NOT EXISTS personal_import(id INTEGER PRIMARY KEY,owner TEXT)"
        )
        store.db.execute("BEGIN IMMEDIATE")
        claimed = store.db.execute(
            "SELECT owner FROM personal_import WHERE id=1"
        ).fetchone()
        if claimed:
            if claimed[0] != owner:
                raise PermissionError("This index already belongs to another browser.")
            return 0
        if store.db.execute(
            "SELECT 1 FROM chats WHERE owner<>? LIMIT 1", (owner,)
        ).fetchone():
            raise PermissionError("Import is disabled for a shared index.")
        # Read only root IDs. LangGraph handles checkpoint deserialization.
        if not conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='checkpoints'"
        ).fetchone():
            return 0
        ids = conn.execute("""SELECT thread_id FROM checkpoints WHERE checkpoint_ns=''
            GROUP BY thread_id ORDER BY MAX(rowid)""").fetchall()
        count = 0
        for (tid,) in ids:
            if (
                not tid
                or store.db.execute("SELECT 1 FROM chats WHERE id=?", (tid,)).fetchone()
            ):
                continue
            snap = manager.state(tid)
            history = manager.messages(snap.values or {})
            if not history:
                continue
            title = next(
                (text[:30] for role, text in history if role == "user"), "New Chat"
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
            store.db.execute(
                "INSERT INTO chats VALUES(?,?,?,?)",
                (owner, tid, time(), json.dumps(row)),
            )
            count += 1
        store.db.execute("INSERT INTO personal_import VALUES(1,?)", (owner,))
        return count
