"""Owner-scoped conversation index. One row per thread."""

import json
import sqlite3
from hashlib import sha256
from pathlib import Path
from threading import RLock
from time import time
from uuid import uuid4

from filelock import FileLock


class ConversationUnavailable(PermissionError):
    """The conversation was removed or is unavailable to this profile."""


def new_row(tid):
    return {
        "id": tid,
        "title": "New Chat",
        "edited": False,
        "titled": False,
        "updated": time(),
        "created": time(),
        "status": "new",
        "execution": "",
        "partial": "",
        "events": [],
        "history": [],
        "error": "",
    }


class Store:
    def __init__(self, path):
        self.path = path
        if path != ":memory:":
            Path(path).parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.lock = RLock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS chats(owner TEXT,id TEXT,updated REAL,data TEXT,PRIMARY KEY(owner,id))"
        )

        self.db.execute(
            "CREATE TABLE IF NOT EXISTS hidden_threads(id TEXT PRIMARY KEY)"
        )
        self.db.execute("CREATE INDEX IF NOT EXISTS chat_ids ON chats(id)")
        self.db.execute(
            "CREATE INDEX IF NOT EXISTS chat_recency ON chats(owner,updated DESC)"
        )

    def lease(self, tid):
        if self.path == ":memory:":
            return None
        folder = Path(str(self.path) + ".locks")
        folder.mkdir(exist_ok=True, mode=0o700)
        return FileLock(
            folder / (sha256(tid.encode()).hexdigest() + ".lock"),
            timeout=0,
            thread_local=False,
        )

    def summaries(self, owner):
        with self.lock:
            rows = self.db.execute(
                """SELECT id,json_extract(data,'$.title'),json_extract(data,'$.status'),json_extract(data,'$.pinned')
                    FROM chats WHERE owner=? ORDER BY updated DESC""",
                (owner,),
            )
            return [
                {
                    "id": tid,
                    "title": title,
                    "status": status,
                    **({"pinned": True} if pinned else {}),
                }
                for tid, title, status, pinned in rows
            ]

    def create(self, owner: str) -> str:
        tid = uuid4().hex
        data = new_row(tid)
        with self.lock, self.db:
            self.db.execute(
                "INSERT INTO chats VALUES(?,?,?,?)",
                (owner, tid, time(), json.dumps(data)),
            )
        return tid

    def list(self, owner):
        with self.lock:
            return [
                json.loads(row[0])
                for row in self.db.execute(
                    "SELECT data FROM chats WHERE owner=? ORDER BY updated DESC",
                    (owner,),
                )
            ]

    def get(self, owner, tid):
        with self.lock:
            row = self.db.execute(
                "SELECT data FROM chats WHERE owner=? AND id=?", (owner, tid)
            ).fetchone()
            if not row:
                raise ConversationUnavailable(
                    "Conversation unavailable for this owner."
                )
            return json.loads(row[0])

    def update(self, owner, tid, **fields):
        with self.lock, self.db:
            data = self.get(owner, tid)
            data.update(fields, updated=time())
            self.db.execute(
                "UPDATE chats SET updated=?,data=? WHERE owner=? AND id=?",
                (time(), json.dumps(data), owner, tid),
            )

    def delete(self, owner, tid):
        with self.lock, self.db:
            if self.get(owner, tid)["status"] == "running":
                raise ValueError("Stop the task before deleting.")
            self.db.execute("INSERT OR IGNORE INTO hidden_threads VALUES(?)", (tid,))
            self.db.execute("DELETE FROM chats WHERE owner=? AND id=?", (owner, tid))


class JSONStore:
    """Small single-process alternative with atomic file replacement."""

    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.lock = RLock()
        self.data = (
            json.loads(self.path.read_text(encoding="utf8"))
            if self.path.exists()
            else {}
        )
        if not isinstance(self.data, dict) or (
            self.data and self.data.get("format") != "arvadio-1"
        ):
            raise ValueError("Expected a Arvadio metadata file.")
        self.data.setdefault("format", "arvadio-1")
        self.data.setdefault("owners", {})

    def write(self, owner, rows):
        import os
        import tempfile

        data = {"format": "arvadio-1", "owners": {**self.data["owners"], owner: rows}}
        with tempfile.NamedTemporaryFile(
            "w", dir=self.path.parent, delete=False
        ) as out:
            json.dump(data, out)
            out.flush()
            os.fsync(out.fileno())
        os.replace(out.name, self.path)
        self.data = data

    def lease(self, tid):
        return None

    def summaries(self, owner):
        return self.list(owner)

    def create(self, owner):
        tid = uuid4().hex
        with self.lock:
            self.write(owner, {**self.data["owners"].get(owner, {}), tid: new_row(tid)})
        return tid

    def get(self, owner, tid):
        with self.lock:
            if tid not in self.data["owners"].get(owner, {}):
                raise ConversationUnavailable(
                    "Conversation unavailable for this owner."
                )
            return json.loads(json.dumps(self.data["owners"][owner][tid]))

    def list(self, owner):
        with self.lock:
            return sorted(
                [self.get(owner, t) for t in self.data["owners"].get(owner, {})],
                key=lambda r: r["updated"],
                reverse=True,
            )

    def update(self, owner, tid, **fields):
        with self.lock:
            row = self.get(owner, tid)
            row.update(fields, updated=time())
            self.write(owner, {**self.data["owners"][owner], tid: row})

    def delete(self, owner, tid):
        with self.lock:
            if self.get(owner, tid)["status"] == "running":
                raise ValueError("Stop the task before deleting.")
            rows = dict(self.data["owners"][owner])
            del rows[tid]
            self.write(owner, rows)
