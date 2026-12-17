"""Owner-scoped conversation index. One row per thread."""

import json
import sqlite3
from hashlib import sha256
from pathlib import Path
from threading import RLock
from time import time
from uuid import uuid4

from filelock import FileLock


class CapacityError(ValueError):
    pass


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
    distributed = False
    hide_deleted_checkpoints = True

    def __init__(self, path):
        self.path = path
        if path != ":memory:":
            Path(path).parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.lock = RLock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        if path != ":memory:":
            self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS arv_schema (revision INTEGER PRIMARY KEY);
            INSERT OR IGNORE INTO arv_schema VALUES(1);
            CREATE TABLE IF NOT EXISTS arv_runs (
                owner TEXT, tid TEXT, execution TEXT PRIMARY KEY, request_key TEXT, digest TEXT,
                tenant TEXT, status TEXT, version TEXT, started REAL, heartbeat REAL,
                finished REAL, stopping INTEGER DEFAULT 0, decision TEXT,
                UNIQUE(owner,tid,request_key));
            CREATE INDEX IF NOT EXISTS arv_state ON arv_runs(status,tenant);
            CREATE INDEX IF NOT EXISTS arv_rate ON arv_runs(owner,started);
            CREATE TABLE IF NOT EXISTS arv_usage (
                execution TEXT PRIMARY KEY, models INTEGER, tools INTEGER,
                input_tokens INTEGER, output_tokens INTEGER, reported INTEGER);
            CREATE TABLE IF NOT EXISTS arv_frames (
                owner TEXT, tid TEXT, execution TEXT, seq INTEGER, payload TEXT,
                PRIMARY KEY(owner,tid,execution,seq));
        """)
        if self.db.execute("SELECT MAX(revision) FROM arv_schema").fetchone()[0] != 1:
            raise ValueError(
                "Unsupported metadata version. Use a compatible Arvadio build."
            )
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

    timestamp = staticmethod(time)

    def begin_write(self):
        self.db.execute("BEGIN IMMEDIATE")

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

    def lookup(self, owner, tid, request_key):
        if request_key:
            with self.lock:
                return self.db.execute(
                    "SELECT execution,digest FROM arv_runs WHERE owner=? AND tid=? AND request_key=?",
                    (owner, tid, request_key),
                ).fetchone()

    def frames(self, owner, tid, execution, cursor):
        with self.lock:
            return self.db.execute(
                "SELECT seq,payload FROM arv_frames WHERE owner=? AND tid=? AND execution=? AND seq>? ORDER BY seq LIMIT 16",
                (owner, tid, execution, cursor),
            ).fetchall()

    def save_ui(self, owner, tid, event, registry):
        from ._ui.events import verify

        with self.lock, self.db:
            self.begin_write()
            row = self.get(owner, tid)
            item = verify(row, event, registry)
            item["state"] = event.payload
            item["revision"] += 1
            self.db.execute(
                "UPDATE chats SET data=? WHERE owner=? AND id=?",
                (json.dumps(row), owner, tid),
            )
            return {
                "revision": item["revision"],
                "type": "ui.patch",
                "message_id": item["message_id"],
                "component_id": event.component_id,
                "schema_version": "1.0",
            }

    def request_stop(self, owner, tid, execution):
        with self.lock, self.db:
            self.db.execute(
                "UPDATE arv_runs SET stopping=1 WHERE owner=? AND tid=? AND execution=? AND status='running'",
                (owner, tid, execution),
            )

    def heartbeat(self, owner, tid, execution):
        with self.lock, self.db:
            result = self.db.execute(
                "UPDATE arv_runs SET heartbeat=? WHERE owner=? AND tid=? AND execution=? AND status='running' RETURNING stopping",
                (time(), owner, tid, execution),
            ).fetchone()
            return not result or bool(result[0])

    def usage(self, owner, after):
        with self.lock:
            rows = self.db.execute(
                """
                SELECT r.execution, r.started, r.finished, r.status, r.version,
                       u.models, u.tools, u.input_tokens, u.output_tokens, u.reported
                FROM arv_runs AS r LEFT JOIN arv_usage AS u USING(execution)
                WHERE r.owner=? AND r.started>=? ORDER BY r.started
            """,
                (owner, after),
            )
            cols = [c[0] for c in rows.description]
            return [dict(zip(cols, row, strict=True)) for row in rows]

    def trace_usage(self, owner, tid, execution):
        with self.lock:
            result = self.db.execute(
                """SELECT r.status, r.started, r.finished, u.tools, u.models, u.reported,u.input_tokens,u.output_tokens FROM arv_runs r LEFT JOIN arv_usage u USING(execution) WHERE r.owner=? AND r.tid=? AND r.execution=?""",
                (owner, tid, execution),
            )
            row = result.fetchone()
            return (
                dict(zip([d[0] for d in result.description], row, strict=True))
                if row
                else None
            )

    def runs(self, owner, tid):
        with self.lock:
            rows = self.db.execute(
                "SELECT execution,status,version,started,finished,stopping,decision FROM arv_runs WHERE owner=? AND tid=? ORDER BY started",
                (owner, tid),
            )
            cols = [c[0] for c in rows.description]
            return [dict(zip(cols, row, strict=True)) for row in rows]

    def update(
        self, owner, tid, *, admission=None, usage=None, ui_event=None, **fields
    ):
        with self.lock, self.db:
            self.begin_write()
            data = self.get(owner, tid)
            now = self.timestamp()
            execution = fields.get("execution", data["execution"])
            if admission:
                (
                    tenant,
                    limit,
                    request_key,
                    digest,
                    decision,
                    global_limit,
                    user_limit,
                    rate,
                ) = admission
                active = self.db.execute(
                    "SELECT count(*),count(CASE WHEN tenant=? THEN 1 END),count(CASE WHEN owner=? THEN 1 END) FROM arv_runs WHERE status='running'",
                    (tenant, owner),
                ).fetchone()
                if (
                    active[0] >= global_limit
                    or active[1] >= limit
                    or active[2] >= user_limit
                ):
                    raise CapacityError(
                        "Concurrent run limit reached. Try again shortly."
                    )
                if (
                    self.db.execute(
                        "SELECT count(*) FROM arv_runs WHERE owner=? AND started>?",
                        (owner, now - 60),
                    ).fetchone()[0]
                    >= rate
                ):
                    raise CapacityError("Too many requests. Try again in a minute.")
                self.db.execute(
                    "INSERT INTO arv_runs(owner,tid,execution,request_key,digest,tenant,status,version,started,heartbeat,decision) VALUES(?,?,?,?,?,?,'running',?,?,?,?)",
                    (
                        owner,
                        tid,
                        execution,
                        request_key,
                        digest,
                        tenant,
                        fields["graph_version"],
                        now,
                        now,
                        decision,
                    ),
                )
                data["seq"] = 0
            elif execution and data["status"] == "running":
                if "status" in fields and fields["status"] != "running":
                    self.db.execute(
                        "UPDATE arv_runs SET status=?,finished=? WHERE owner=? AND tid=? AND execution=?",
                        (fields["status"], now, owner, tid, execution),
                    )
                    if usage is not None:
                        self.db.execute(
                            "INSERT INTO arv_usage VALUES(?,?,?,?,?,?) ON CONFLICT(execution) DO UPDATE SET models=excluded.models,tools=excluded.tools,input_tokens=excluded.input_tokens,output_tokens=excluded.output_tokens,reported=excluded.reported",
                            (
                                execution,
                                usage["models"],
                                usage["tools"],
                                usage["input_tokens"],
                                usage["output_tokens"],
                                usage["reported"],
                            ),
                        )
                    if fields["status"] == "waiting":
                        fields["waiting_since"] = now
                payload = {}
                if ui_event:
                    for event in ui_event:
                        seq = data["seq"] = data.get("seq", 0) + 1
                        self.db.execute(
                            "INSERT INTO arv_frames VALUES(?,?,?,?,?)",
                            (
                                owner,
                                tid,
                                execution,
                                seq,
                                json.dumps({"ui": {**event, "sequence": seq}}),
                            ),
                        )
                    self.db.execute(
                        "DELETE FROM arv_frames WHERE owner=? AND tid=? AND execution=? AND seq<=?",
                        (owner, tid, execution, seq - 128),
                    )
                if "events" in fields:
                    payload["events"] = [
                        e
                        for e in fields["events"]
                        if e["type"] in ("tool", "agent", "progress")
                    ]
                if "partial" in fields and fields.get("status", "running") == "running":
                    old = data["partial"]
                    text = fields["partial"]
                    payload.update(
                        {"delta": text[len(old) :]}
                        if text.startswith(old)
                        else {"replace": text}
                    )
                if payload:
                    seq = data["seq"] = data.get("seq", 0) + 1
                    self.db.execute(
                        "INSERT INTO arv_frames VALUES(?,?,?,?,?)",
                        (owner, tid, execution, seq, json.dumps(payload)),
                    )
                    self.db.execute(
                        "DELETE FROM arv_frames WHERE owner=? AND tid=? AND execution=? AND seq<=?",
                        (owner, tid, execution, seq - 128),
                    )
            data.update(fields, updated=now)
            self.db.execute(
                "UPDATE chats SET updated=?,data=? WHERE owner=? AND id=?",
                (now, json.dumps(data), owner, tid),
            )

    def delete(self, owner, tid):
        with self.lock, self.db:
            self.begin_write()
            if self.get(owner, tid)["status"] == "running":
                raise ValueError("Stop the task before deleting.")
            self.db.execute(
                "DELETE FROM arv_usage WHERE execution IN (SELECT execution FROM arv_runs WHERE owner=? AND tid=?)",
                (owner, tid),
            )
            self.db.execute(
                "DELETE FROM arv_frames WHERE owner=? AND tid=?", (owner, tid)
            )
            self.db.execute(
                "DELETE FROM arv_runs WHERE owner=? AND tid=?", (owner, tid)
            )
            # Only external checkpoints can reappear during a later history sync.
            if self.hide_deleted_checkpoints:
                self.db.execute(
                    "INSERT INTO hidden_threads VALUES(?) ON CONFLICT(id) DO NOTHING",
                    (tid,),
                )
            self.db.execute("DELETE FROM chats WHERE owner=? AND id=?", (owner, tid))


class JSONStore:
    """Small single-process alternative with atomic file replacement."""

    distributed = False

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
