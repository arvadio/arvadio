"""Same-origin API for the bundled client. Runs survive a disconnected browser."""

import asyncio
import hashlib
import json
import secrets
import sqlite3
import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from .engine import Manager, SubmissionError
from .feedback import diagnosis, storage_error
from .migration import HistoryConflict, sync_history
from .store import ConversationUnavailable
from .uploads import BodyLimit, Document, decode


class Turn(BaseModel):
    files: list[Document] = Field(default_factory=list, max_length=5)
    id: str
    execution: str
    prompt: str | None = None
    answers: dict[str, Any] | None = None
    regenerate: bool = False


class Edit(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=120)
    pinned: bool | None = None


def application(
    agent,
    title,
    description,
    threads,
    storage,
    personal,
    history,
    discover,
    accent,
    placeholder,
    suggestions,
    options,
):
    saver = getattr(agent, "checkpointer", None)
    if personal and history == "browser":
        raise ValueError("Choose either a personal database or browser isolation.")
    temporary = isinstance(saver, InMemorySaver)
    key = hashlib.sha256(str(Path(sys.argv[0]).resolve()).encode()).hexdigest()[:16]
    path = str(
        storage
        or (
            Path(".arvadio") / (key + (".local" if personal else "") + ".sqlite")
            if saver and not temporary
            else ":memory:"
        )
    )
    manager = Manager(agent, path, **options)
    store = manager.store
    app = FastAPI(title=title, docs_url=None, redoc_url=None, openapi_url=None)
    cookie = "arvadio_" + key
    app.state.manager = manager

    app.add_middleware(BodyLimit)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError):
        return JSONResponse(
            {
                "detail": "The request has missing or invalid fields. Check the input and reload the app if it was recently updated."
            },
            422,
        )

    @app.middleware("http")
    async def guard(request: Request, call_next):
        if not request.url.path.startswith("/api/"):
            return await call_next(request)
        origin = request.headers.get("origin")
        if (
            origin and origin != str(request.base_url).rstrip("/")
        ) or request.headers.get("x-arvadio") != "1":
            return JSONResponse(
                {"detail": "Open the app using its own address and reload."}, 403
            )
        if personal and (
            not request.client
            or request.client.host not in ("127.0.0.1", "::1")
            or request.url.hostname not in ("localhost", "127.0.0.1", "::1")
        ):
            return JSONResponse(
                {"detail": "Personal history is only available on this computer."}, 403
            )
        token = request.cookies.get(cookie)
        new = not token
        if not token:
            token = secrets.token_urlsafe(32)
        request.state.owner = (
            "local" if personal else hashlib.sha256(token.encode()).hexdigest()
        )
        try:
            response = await call_next(request)
        except ConversationUnavailable:
            return JSONResponse(
                {"detail": "This chat is unavailable. Refresh the chat list."}, 404
            )
        except HistoryConflict:
            return JSONResponse(
                {
                    "detail": "Choose a separate sidebar file for your personal database."
                },
                409,
            )
        except (sqlite3.Error, PermissionError) as exc:
            return JSONResponse({"detail": storage_error(exc)}, 503)
        except SubmissionError as exc:
            return JSONResponse({"detail": str(exc)}, 409)
        except Exception as exc:  # noqa: BLE001 - never expose provider details
            code, hint = diagnosis(exc)
            if code == "RUN01":
                hint = "Could not load this conversation. Check the saver connection and message format."
            return JSONResponse({"detail": hint, "code": code}, 500)
        if new and not personal:
            response.set_cookie(
                cookie,
                token,
                httponly=True,
                samesite="strict",
                secure=request.url.scheme == "https",
                max_age=31536000,
            )
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/health")
    def health():
        return PlainTextResponse("ok")

    @app.get("/api/config")
    def config():
        return {
            "title": title,
            "description": description,
            "threads": threads,
            "accent": accent,
            "placeholder": placeholder,
            "suggestions": suggestions or [],
            "uploads": manager.file_mapper is not None,
            "maxChars": manager.max_chars,
            "personal": personal,
            "temporary": temporary or (not saver and path == ":memory:"),
        }

    @app.get("/api/chats")
    def chats(request: Request, refresh: bool = False):
        owner = request.state.owner
        if personal and refresh:
            try:
                sync_history(manager, owner, discover=discover)
            except NotImplementedError:
                raise HTTPException(
                    422,
                    "Your saver cannot list threads. Provide a thread_ids function.",
                )
        return [
            {k: r.get(k) for k in ("id", "title", "status", "pinned")}
            for r in store.summaries(owner)
            if r["status"] != "new"
        ]

    @app.post("/api/chats")
    def create(request: Request):
        return {"id": store.create(request.state.owner)}

    @app.patch("/api/chat")
    def edit(request: Request, id: str, body: Edit):
        changes = body.model_dump(exclude_none=True)
        if body.title:
            changes["edited"] = True
        store.update(request.state.owner, id, **changes)
        return {"ok": True}

    @app.delete("/api/chat")
    def delete(request: Request, id: str):
        try:
            store.delete(request.state.owner, id)
        except ValueError:
            raise HTTPException(409, "Stop the response before deleting this chat.")
        return {"ok": True}

    @app.get("/api/chat")
    def view(request: Request, id: str):
        row, waiting, pending = manager.view(request.state.owner, id)
        if not manager.debug:
            row.pop("error", None)
        row["waiting"] = [{"id": i.id, "value": i.value} for i in waiting]
        row["pending"] = pending
        row["regenerate"] = manager.allow_regenerate and (
            not manager.graph or bool(row.get("replay"))
        )
        row["canContinue"] = manager.saved and row.get("limited", False)
        return row

    @app.post("/api/run")
    def run(request: Request, body: Turn):
        owner = request.state.owner
        manager.submit(
            owner,
            body.id,
            body.execution,
            files=decode(body.files),
            prompt=body.prompt,
            answers=body.answers,
            regenerate=body.regenerate,
        )
        return {"execution": store.get(owner, body.id)["execution"]}

    @app.post("/api/stop")
    def stop(request: Request, body: Turn):
        manager.cancel(request.state.owner, body.id, body.execution)
        return {"ok": True}

    @app.get("/api/events")
    def events(request: Request, id: str, execution: str):
        owner = request.state.owner
        store.get(owner, id)

        async def stream():
            sent = ""
            ticks = 0
            previous_events = []
            while True:
                row = await run_in_threadpool(store.get, owner, id)
                if row["execution"] != execution or row["status"] != "running":
                    yield 'data: {"done":true}\n\n'
                    break
                events = [
                    e
                    for e in row["events"]
                    if e["type"] in ("tool", "agent", "progress")
                ]
                if events != previous_events:
                    yield "data: " + json.dumps({"events": events}) + "\n\n"
                    previous_events = events
                text = row["partial"]
                if text != sent:
                    payload = (
                        {"delta": text[len(sent) :]}
                        if text.startswith(sent)
                        else {"replace": text}
                    )
                    yield "data: " + json.dumps(payload) + "\n\n"
                    sent = text
                if ticks % 150 == 0:
                    yield ": connected\n\n"
                ticks += 1
                await asyncio.sleep(0.06)

        return StreamingResponse(
            stream(),
            media_type="text/event-stream",
            headers={"X-Accel-Buffering": "no"},
        )

    app.mount("/", StaticFiles(directory=Path(__file__).with_name("static"), html=True))
    return app
