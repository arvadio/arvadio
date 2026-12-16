"""Mounted support desk. Local records only. No real payouts."""

import os
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from threading import RLock

from fastapi import FastAPI
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.types import interrupt

import arvadio


def create(directory, authenticate, *, brand="Dispatch", accent="#af92ff"):
    root = Path(directory)
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock = RLock()
    graph_db = sqlite3.connect(root / "graph.sqlite", check_same_thread=False)
    orders = sqlite3.connect(root / "orders.sqlite", check_same_thread=False)
    orders.executescript("""
    CREATE TABLE IF NOT EXISTS orders(tenant TEXT,customer TEXT,reference TEXT,amount INTEGER,PRIMARY KEY(tenant,customer,reference));
    INSERT OR IGNORE INTO orders VALUES('demo','alex','A104',1200);
    CREATE TABLE IF NOT EXISTS refunds(tenant TEXT,customer TEXT,reference TEXT,amount INTEGER,PRIMARY KEY(tenant,customer,reference));
    """)

    def review(state):
        actor = arvadio.current_principal()
        reference = state["messages"][-1].content.strip()
        key = actor.tenant, actor.subject, reference
        with lock:
            record = orders.execute(
                "SELECT amount FROM orders WHERE tenant=? AND customer=? AND reference=?",
                key,
            ).fetchone()
        if not record:
            return {"messages": [("assistant", "No matching order.")]}
        cents = record[0]
        choice = interrupt(
            {
                "question": f"Record a test refund of {cents} cents for {reference}?",
                "choices": ["Approve", "Reject"],
            }
        )
        result = "Declined"
        if choice == "Approve" and "manager" in actor.roles:
            with lock, orders:
                written = orders.execute(
                    "INSERT OR IGNORE INTO refunds VALUES(?,?,?,?)", (*key, cents)
                ).rowcount
            result = "Test refund recorded" if written else "Already recorded"
        return {"messages": [("assistant", result)]}

    graph = (
        StateGraph(MessagesState)
        .add_node("review", review)
        .add_edge(START, "review")
        .compile(checkpointer=SqliteSaver(graph_db))
    )

    def policy(user, operation):
        if operation == "approve":
            return "manager" in user.roles
        return "support" in user.roles and operation in {
            "GET /api/config",
            "GET /api/chats",
            "POST /api/chats",
            "GET /api/chat",
            "PATCH /api/chat",
            "POST /api/run",
            "GET /api/events",
            "POST /api/stop",
            "GET /api/export",
            "GET /api/usage",
        }

    def ready():
        with lock:
            return orders.execute("SELECT 1 FROM orders LIMIT 1").fetchone() is not None

    ui = arvadio.create_app(
        graph,
        title=f"{brand} support",
        brand=brand,
        accent=accent,
        storage=root / "metadata.sqlite",
        production=arvadio.Production(authenticate, policy, "support-v1", ready=ready),
        suggestions=["A104"],
        description="Check a test order and review the proposed refund.",
    )

    @asynccontextmanager
    async def lifespan(app):
        try:
            async with ui.router.lifespan_context(ui):
                yield
        finally:
            if not ui.state.manager.active:
                ui.state.manager.store.db.close()
                graph_db.close()
                orders.close()

    host = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    @host.get("/about")
    def about():
        return {"service": brand}

    host.mount("/assistant", ui)
    return host


def factory():
    authenticate = arvadio.oidc_identity(
        os.environ["OIDC_ISSUER"], os.environ["OIDC_AUDIENCE"], os.environ["OIDC_JWKS"]
    )
    return create(
        os.environ.get("DATA_ROOT", "./.arvadio"),
        authenticate,
        brand=os.environ.get("BRAND", "Dispatch"),
        accent=os.environ.get("ACCENT", "#af92ff"),
    )
