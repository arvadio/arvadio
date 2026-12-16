"""Shared PostgreSQL metadata and durable work queue. One connection per process."""

from __future__ import annotations

import json
import logging
from contextlib import ExitStack, contextmanager
from threading import Event, RLock, Thread
from uuid import uuid4

from langchain_core.messages import HumanMessage
from langgraph.runtime import RunControl
from langgraph.types import Command

from ._ui.capabilities import client_types
from .policy import Principal, _current
from .store import Store

log = logging.getLogger("arvadio.queue")

DDL = """
CREATE TABLE IF NOT EXISTS chats(owner text,id text,updated double precision,data text,PRIMARY KEY(owner,id));
CREATE INDEX IF NOT EXISTS chat_recency ON chats(owner,updated DESC);
CREATE TABLE IF NOT EXISTS hidden_threads(id text PRIMARY KEY);
CREATE TABLE IF NOT EXISTS arv_runs(owner text,tid text,execution text PRIMARY KEY,request_key text,digest text,
tenant text,status text,version text,started double precision,heartbeat double precision,
finished double precision,stopping integer default 0,decision text,unique(owner,tid,request_key));
CREATE INDEX IF NOT EXISTS arv_state ON arv_runs(status,tenant);
CREATE INDEX IF NOT EXISTS arv_rate ON arv_runs(owner,started);
CREATE TABLE IF NOT EXISTS arv_usage(execution text PRIMARY KEY,models integer,tools integer,input_tokens bigint,output_tokens bigint,reported integer);
CREATE TABLE IF NOT EXISTS arv_frames(owner text,tid text,execution text,seq bigint,payload text,PRIMARY KEY(owner,tid,execution,seq));
CREATE TABLE IF NOT EXISTS jobs(execution text PRIMARY KEY REFERENCES arv_runs ON DELETE CASCADE,
body text NOT NULL,attempt int default 0,available timestamptz default now(),token text,attempt_limit int NOT NULL);
CREATE INDEX IF NOT EXISTS claimable ON jobs(available);
CREATE TABLE IF NOT EXISTS workers(worker text PRIMARY KEY,version text,seen timestamptz);
"""


class Database:
    """Translate fixed Store queries, never application input. Caller holds the store lock."""

    def __init__(self, dsn):
        import psycopg

        self.driver = psycopg
        self.dsn = dsn
        self.conn = None
        self.transactions = []

    def connection(self):
        if self.conn is None or self.conn.closed:
            if self.transactions:
                raise ConnectionError("Transaction disconnected")
            self.conn = self.driver.connect(
                self.dsn,
                autocommit=True,
                connect_timeout=5,
                options="-c statement_timeout=10000 -c lock_timeout=5000 -c idle_in_transaction_session_timeout=30000 -c search_path=arvadio,pg_catalog",
            )
        return self.conn

    def __enter__(self):
        tx = self.connection().transaction()
        tx.__enter__()
        self.transactions.append(tx)
        return self

    def __exit__(self, *args):
        return self.transactions.pop().__exit__(*args)

    def execute(self, sql, args=()):
        return self.connection().execute(sql.replace("?", "%s"), args)


class LostClaim(Exception):
    """The worker no longer owns this execution."""


class Postgres(Store):
    distributed = True

    def __init__(self, dsn, policy):
        self.lock = RLock()
        self.path = "postgresql"
        self.policy = policy
        self.worker_id = None
        try:
            self.db = Database(dsn)
        except ImportError as e:
            raise RuntimeError(
                "Install arvadio[postgres] for distributed storage."
            ) from e
        with self.db:
            self.db.execute("SELECT pg_advisory_xact_lock(504820916)")
            self.db.execute("CREATE SCHEMA IF NOT EXISTS arvadio")
            for stmt in DDL.split(";"):
                if stmt.strip():
                    self.db.execute(stmt)

    def close(self):
        with self.lock:
            if self.db.conn:
                try:
                    if self.worker_id and not self.db.conn.closed:
                        self.db.execute(
                            "DELETE FROM workers WHERE worker=?", (self.worker_id,)
                        )
                finally:
                    self.db.conn.close()

    def begin_write(self):
        # The surrounding Database context starts the transaction.
        pass

    def timestamp(self):
        return self.db.execute(
            "SELECT extract(epoch from clock_timestamp())::double precision"
        ).fetchone()[0]

    def ready(self):
        with self.lock:
            return self.db.execute(
                "SELECT EXISTS(SELECT 1 FROM workers WHERE version=? AND (?::text IS NULL OR worker=?) AND seen>now()-interval '10 seconds')",
                (self.policy.graph_version, self.worker_id, self.worker_id),
            ).fetchone()[0]

    @contextmanager
    def lease(self, tid):
        with self.lock, self.db:
            self.db.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(?, 9173))", (tid,)
            )
            yield

    def summaries(self, owner):
        with self.lock:
            rows = self.db.execute(
                "SELECT id,data::jsonb->>'title',data::jsonb->>'status',data::jsonb->'pinned' FROM chats WHERE owner=? ORDER BY updated DESC",
                (owner,),
            )
            return [
                {"id": t, "title": title, "status": status, "pinned": bool(pin)}
                for t, title, status, pin in rows
            ]

    def save_ui(self, owner, tid, event, registry):
        with self.lease(tid):
            return super().save_ui(owner, tid, event, registry)

    def delete(self, owner, tid):
        with self.lease(tid):
            super().delete(owner, tid)

    def update(self, owner, tid, *, job=None, fence=None, **fields):
        with self.lease(tid):
            if job:
                self.db.execute("SELECT pg_advisory_xact_lock(504820917)")
                fields["draft"] = job["prompt"]
            if fence:
                hit = self.db.execute(
                    "SELECT execution FROM jobs WHERE token=? AND available>clock_timestamp() FOR UPDATE",
                    (fence,),
                ).fetchone()
                if not hit or self.get(owner, tid)["execution"] != hit[0]:
                    raise LostClaim
                if "status" in fields:
                    fields["draft"] = None
                    self.db.execute("DELETE FROM jobs WHERE token=?", (fence,))
            super().update(owner, tid, **fields)
            if job:
                self.db.execute(
                    "INSERT INTO jobs(execution,body,attempt_limit) VALUES(?,?,?)",
                    (fields["execution"], json.dumps(job), self.policy.max_attempts),
                )

    def heartbeat(self, owner, tid, execution, fence):
        with self.lock, self.db:
            renewed = self.db.execute(
                "UPDATE jobs SET available=clock_timestamp()+? * interval '1 second' WHERE execution=? AND token=? AND available>clock_timestamp() RETURNING execution",
                (self.policy.lease_seconds, execution, fence),
            ).fetchone()
            return not renewed or super().heartbeat(owner, tid, execution)

    def register(self, worker):
        with self.lock, self.db:
            self.db.execute(
                "INSERT INTO workers VALUES(?,?,now()) ON CONFLICT(worker) DO UPDATE SET seen=now()",
                (worker, self.policy.graph_version),
            )
            self.db.execute("DELETE FROM workers WHERE seen<now()-interval '1 hour'")

    def claim(self):
        with self.lock, self.db:
            row = self.db.execute(
                """SELECT r.owner,r.tid,j.execution,j.body,j.attempt,j.attempt_limit,r.stopping
            FROM jobs j JOIN arv_runs r USING(execution)
            WHERE j.available<=clock_timestamp() AND r.version=? AND r.status='running'
            ORDER BY j.available LIMIT 1 FOR UPDATE OF j SKIP LOCKED""",
                (self.policy.graph_version,),
            ).fetchone()
            if not row:
                return None
            owner, tid, execution, raw, attempt, limit, stopping = row
            fence = uuid4().hex
            self.db.execute(
                "UPDATE jobs SET token=?,attempt=attempt+1,available=clock_timestamp()+? * interval '1 second' WHERE execution=?",
                (fence, self.policy.lease_seconds, execution),
            )
            return (
                (owner, tid),
                execution,
                json.loads(raw),
                fence,
                attempt,
                min(limit, self.policy.max_attempts),
                stopping,
            )


class Coordinator(Thread):
    def __init__(self, manager):
        super().__init__(daemon=True)
        self.halt = Event()
        self.manager = manager
        self.worker = uuid4().hex
        manager.store.worker_id = self.worker

    def run(self):
        from time import monotonic

        last = 0
        m = self.manager
        while not self.halt.is_set():
            try:
                if monotonic() - last > 2:
                    m.store.register(self.worker)
                    last = monotonic()
                with m.store.lock:
                    job = m.store.claim() if len(m.active) < m.max_workers else None
                    if job:
                        control = RunControl()
                        m.active[job[0]] = control
                        Thread(
                            target=self.execute, args=(control, *job), daemon=True
                        ).start()
                        continue
                self.halt.wait(0.1)
            except Exception as exc:  # noqa: BLE001 - retry queue access after database failover
                log.warning(
                    "DB01 · Worker queue · %s · Retrying worker connection.",
                    type(exc).__name__,
                )
                self.halt.wait(1)

    def execute(self, control, key, execution, job, fence, attempt, limit, stopping):
        m = self.manager
        policy = m.production
        try:

            def finish(status, hint):
                m.store.update(*key, status=status, hint=hint, fence=fence)

            if stopping:
                finish("cancelled", "Cancellation requested.")
                return
            if attempt >= limit:
                finish(
                    "interrupted",
                    "Worker disconnected. Check external effects before retrying.",
                )
                return
            user = policy.resolve(job["tenant"], job["subject"])
            if (
                not isinstance(user, Principal)
                or user.owner != key[0]
                or policy.authorize(user, "POST /api/run") is not True
            ):
                finish("failed", "Access changed. Sign in and try again.")
                return
            _current.set(user)
            client_types.set(job["types"])
            row = m.store.get(*key)
            prompt = job["prompt"]
            data = prompt
            if job["answers"] is not None:
                from time import time

                if (
                    policy.authorize(user, "approve") is not True
                    or time() - row.get("waiting_since", 0) > policy.approval_seconds
                ):
                    finish("failed", "Review permission expired.")
                    return
                data = Command(resume=job["answers"])
            elif m.graph and prompt is not None:
                data = {"messages": [HumanMessage(content=prompt)]}
            if m.store.heartbeat(*key, execution, fence):
                finish("cancelled", "Cancellation requested.")
                return
            if attempt:
                m.store.update(*key, fence=fence, partial="", events=[])
            m.run(
                key,
                execution,
                data,
                row,
                control,
                None,
                ExitStack(),
                (),
                prompt if job["ui"] else None,
                job["isolated"],
                fence,
            )
        except LostClaim:
            log.warning("Discarded a stale worker result.")
        except Exception as exc:  # noqa: BLE001 - abandoned claims expire and are reconciled
            log.warning(
                "Run %s · Worker claim or identity · %s · Awaiting reconciliation.",
                execution[:10],
                type(exc).__name__,
            )
        finally:
            with m.store.lock:
                if m.active.get(key) is control:
                    m.active.pop(key, None)
