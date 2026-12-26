"""Same-origin API for the bundled client. Runs survive a disconnected browser."""

import asyncio
import hashlib
import json
import logging
import secrets
import sqlite3
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import BaseModel, Field
from starlette._utils import get_route_path
from starlette.concurrency import run_in_threadpool

from ._ui.capabilities import client_types
from ._ui.events import verify
from ._ui.schema import Action, DisplayIssue, walk
from ._ui.schema import Event as UIEvent
from .engine import Manager, SubmissionError
from .feedback import diagnosis, diagnostics, storage_error
from .migration import HistoryConflict, sync_history
from .policy import Principal, _current
from .store import CapacityError, ConversationUnavailable, Store
from .uploads import BodyLimit, Document, decode


class Turn(BaseModel):
    action: Action | None = None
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
    production,
    brand,
    logo,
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
    registry,
    theme,
    font,
    custom_css,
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
    manager = Manager(agent, path, production=production, **options)
    manager.registry = registry
    store = manager.store

    @asynccontextmanager
    async def lifespan(app):
        manager.draining = False
        await run_in_threadpool(manager.reconcile)
        coordinator = None
        if store.distributed and production.worker_mode != "api":
            from ._postgres import Coordinator

            coordinator = Coordinator(manager)
            coordinator.start()
        try:
            yield
        finally:
            manager.draining = True
            if coordinator:
                coordinator.halt.set()
                await run_in_threadpool(coordinator.join, 5)
            for _ in range(50):
                if not manager.active:
                    break
                await asyncio.sleep(0.1)
            for control in list(manager.active.values()):
                control.request_drain("Server stopping")
            if store.distributed and not manager.active:
                await run_in_threadpool(store.close)

    app = FastAPI(
        title=title,
        version="1.0.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    cookie = "arvadio_" + key
    app.state.manager = manager
    app.state.persistence = {
        "metadata": "PostgreSQL"
        if store.distributed
        else "Memory"
        if path == ":memory:"
        else "JSON"
        if path.endswith(".json")
        else "SQLite",
        "checkpoints": "Process memory"
        if temporary
        else "Graph checkpointer"
        if saver
        else "None",
        "history": "Personal database · all local browsers"
        if personal
        else "Separate browser histories",
    }

    app.add_middleware(BodyLimit)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError):
        known = (
            set(Turn.model_fields)
            | set(Edit.model_fields)
            | set(UIEvent.model_fields)
            | set(Document.model_fields)
        )
        issues = []
        for error in exc.errors()[:10]:
            location = ".".join(
                str(part)
                for part in error["loc"][1:3]
                if type(part) is int or part in known
            )
            issues.append(
                {
                    "field": location or "request",
                    "reason": "required" if error["type"] == "missing" else "invalid",
                }
            )
        return JSONResponse(
            {
                "code": "INPUT01",
                "issues": issues,
                "detail": "The request has missing or invalid fields. Check the input and reload the app if it was recently updated.",
            },
            422,
        )

    def local_debug(request):
        return bool(
            manager.debug
            and not production
            and request.client
            and request.client.host in ("127.0.0.1", "::1")
            and request.url.hostname in ("localhost", "127.0.0.1", "::1")
        )

    def log_request_failure(exc, stage="API request"):
        code, hint = diagnosis(exc)
        logging.getLogger("arvadio.server").error(
            "%s · %s · %s · %s%s",
            code,
            stage,
            type(exc).__name__,
            hint,
            "\n" + diagnostics(exc) if manager.debug else "",
        )

    @app.middleware("http")
    async def guard(request: Request, call_next):
        route = get_route_path(request.scope)
        if (
            store.distributed
            and production.worker_mode == "worker"
            and route not in ("/health", "/ready")
        ):
            return PlainTextResponse("Worker only", 404)
        if route == "/arvadio-preview.html" and request.method == "GET":
            from fastapi.responses import HTMLResponse

            return HTMLResponse(
                """<!doctype html><script>
                if (parent !== window) addEventListener("message", function load(e) {
                  const data=e.data;
                  if (e.source !== parent || e.origin !== location.origin ||
                      data?.type !== "arvadio.preview.v1" || typeof data.html !== "string" ||
                      data.html.length > 30000) return;
                  removeEventListener("message", load);
                  document.open();
                  let reported=false;
                  function report(line) {
                    if (reported) return;
                    reported=true;
                    parent.postMessage({type:"arvadio.preview.error.v1",line}, e.origin);
                  }
                  addEventListener("error", event=>report(event.lineno||0));
                  addEventListener("unhandledrejection", ()=>report(0));
                  document.write(data.html);
                  document.close();
                });
                </script>""",
                headers={
                    "Content-Security-Policy": "sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; media-src data: blob:; worker-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'self'",
                    "Referrer-Policy": "no-referrer",
                    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
                },
            )
        if not route.startswith("/api/"):
            response = await call_next(request)
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'self'"
            )
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["Referrer-Policy"] = "no-referrer"
            return response
        origin = request.headers.get("origin")
        if (
            origin and origin != f"{request.url.scheme}://{request.url.netloc}"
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
        if production:
            if request.url.scheme != "https":
                return JSONResponse({"detail": "This service requires HTTPS."}, 403)
            try:
                user = await run_in_threadpool(production.authenticate, request)
            except Exception as exc:  # noqa: BLE001 - isolate operator callbacks and fail closed
                log_request_failure(exc, "authentication")
                user = None
            if not isinstance(user, Principal):
                return JSONResponse(
                    {"detail": "Sign in to access this application."}, 401
                )
            operation = request.method + " " + route
            try:
                allowed = await run_in_threadpool(production.authorize, user, operation)
            except Exception as exc:  # noqa: BLE001 - isolate operator callbacks and fail closed
                log_request_failure(exc, "authorization")
                allowed = False
            if allowed is not True:
                return JSONResponse({"detail": "Permission required."}, 403)
            _current.set(user)
            request.state.principal = user
        installed = request.headers.get("x-arvadio-components")
        client_types.set(
            frozenset(installed[:4096].split(",")) if installed is not None else None
        )
        token = request.cookies.get(cookie)
        new = not token
        if not token:
            token = secrets.token_urlsafe(32)
        request.state.owner = (
            "local" if personal else hashlib.sha256(token.encode()).hexdigest()
        )
        if production:
            request.state.owner = user.owner
            new = False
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
            log_request_failure(exc)
            return JSONResponse({"detail": storage_error(exc)}, 503)
        except CapacityError as exc:
            return JSONResponse({"detail": str(exc)}, 429, headers={"Retry-After": "5"})
        except SubmissionError as exc:
            return JSONResponse({"detail": str(exc)}, 409)
        except Exception as exc:  # noqa: BLE001 - never expose provider details
            log_request_failure(exc)
            if store.distributed and isinstance(
                exc,
                (
                    ConnectionError,
                    store.db.driver.OperationalError,
                    store.db.driver.InterfaceError,
                ),
            ):
                return JSONResponse(
                    {
                        "detail": "Storage temporarily unavailable. Reload the conversation and retry with the same request key."
                    },
                    503,
                    headers={"Retry-After": "5"},
                )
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

    @app.get("/ready")
    def ready():
        try:
            if (
                manager.draining
                or (store.distributed and not store.ready())
                or (production and production.ready and production.ready() is not True)
            ):
                raise RuntimeError
            if isinstance(store, Store):
                with store.lock:
                    store.db.execute("SELECT 1 FROM chats LIMIT 1").fetchone()
        except Exception as exc:  # noqa: BLE001 - isolate operator callbacks and fail closed
            log_request_failure(exc, "readiness")
            return PlainTextResponse("unavailable", 503)
        return PlainTextResponse("ready")

    @app.get("/api/config")
    def config():
        return {
            "playground": registry.playground.model_dump(),
            "theme": theme,
            "font": font,
            "css": custom_css,
            "assets": registry.assets if registry.mode != "off" else {},
            "ui": registry.mode,
            "brand": brand,
            "logo": logo,
            "protocol": 1,
            "idempotency": isinstance(store, Store),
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

    @app.get("/api/usage")
    def usage(request: Request, after: int = 0):
        """Owner-scoped run counts since a Unix timestamp. Missing usage is unknown."""
        if not isinstance(store, Store):
            raise HTTPException(
                422, "Use SQLite or PostgreSQL metadata to export run usage."
            )
        return {
            "format": "arvadio-usage-1",
            "runs": store.usage(request.state.owner, after),
        }

    @app.get("/api/export")
    def export(request: Request, id: str):
        owner = request.state.owner
        row, _, _ = manager.view(owner, id)
        if request.headers.get("x-arvadio-ui") == "1.0":
            registry.public(
                row, request.headers.get("x-arvadio-sandbox") == "motion-v1"
            )
        else:
            row.pop("surfaces", None)
        return {
            **({"surfaces": row["surfaces"]} if row.get("surfaces") else {}),
            "format": "arvadio-1",
            "id": id,
            "title": row["title"],
            "messages": row["history"],
            "runs": store.runs(owner, id) if isinstance(store, Store) else [],
        }

    @app.delete("/api/chat")
    def delete(request: Request, id: str):
        try:
            owner = request.state.owner
            if production and production.purge:
                from filelock import Timeout

                try:
                    with store.lock, store.lease(id):
                        if store.get(owner, id)["status"] == "running":
                            raise ValueError
                        production.purge(request.state.principal, id)
                        store.delete(owner, id)
                except Timeout:
                    raise HTTPException(
                        409, "Stop the response before deleting this chat."
                    ) from None
            else:
                store.delete(owner, id)
        except ValueError:
            raise HTTPException(409, "Stop the response before deleting this chat.")
        with store.lock:
            manager.errors.pop((owner, id), None)
            manager.warnings.pop((owner, id), None)
            if manager.debug:
                retained = [
                    entry for entry in manager.diagnostics if entry[0] != (owner, id)
                ]
                manager.diagnostics.clear()
                manager.diagnostics.extend(retained)
        return {"ok": True}

    @app.get("/api/chat")
    def view(request: Request, id: str):
        row, waiting, pending = manager.view(request.state.owner, id)
        if request.headers.get("x-arvadio-ui") == "1.0":
            registry.public(
                row, request.headers.get("x-arvadio-sandbox") == "motion-v1"
            )
        else:
            row.pop("surfaces", None)
        if local_debug(request) and isinstance(store, Store):
            row["traceEnabled"] = True
        if not local_debug(request):
            row.pop("error", None)
        row["waiting"] = [{"id": i.id, "value": i.value} for i in waiting]
        row["pending"] = pending
        row["regenerate"] = manager.allow_regenerate and (
            not manager.graph or bool(row.get("replay"))
        )
        row["canContinue"] = manager.saved and row.get("limited", False)
        return row

    @app.post("/api/validate-display")
    def validate_display(request: Request, id: str, body: dict[str, Any]):
        """Check a declarative v1 tree without invoking a graph, renderer or repair."""
        from pydantic import ValidationError

        if not local_debug(request) or registry.mode == "off":
            raise HTTPException(
                403, "Display validation requires local debug mode and enabled UI."
            )
        store.get(request.state.owner, id)
        try:
            if (
                len(json.dumps(body, allow_nan=False).encode())
                > registry.display.max_bytes
            ):
                raise HTTPException(
                    422, "Reduce the display size to the configured byte limit."
                )
            tree, _ = registry.parse(body, registry.allowed())
        except DisplayIssue as error:
            raise HTTPException(422, str(error)) from None
        except ValidationError as error:
            problem = error.errors(
                include_input=False, include_context=False, include_url=False
            )[0]
            path = ".".join(
                str(v)
                for v in problem["loc"]
                if isinstance(v, int)
                or v
                in {
                    "children",
                    "type",
                    "id",
                    "data",
                    "schema_version",
                    "props",
                    "value",
                }
            )
            raise HTTPException(
                422,
                f"Check {path or 'root'} ({problem['type']}). See the v1 component guide.",
            ) from None
        except (TypeError, ValueError, RecursionError):
            raise HTTPException(
                422, "Check permitted types, unique IDs, data and field references."
            ) from None
        return {"valid": True, "nodes": sum(1 for _ in walk(tree))}

    @app.get("/api/trace")
    def trace(request: Request, id: str):
        if not isinstance(store, Store) or not (
            local_debug(request) or production and registry.permit("trace:read")
        ):
            raise HTTPException(
                403, "Developer traces require local debug mode or trace:read access."
            )
        owner = request.state.owner
        row = store.get(owner, id)
        warning = manager.warnings.get((owner, id))
        records = []
        if local_debug(request):
            with store.lock:
                records = [
                    record
                    for key, execution, record in manager.diagnostics
                    if key == (owner, id) and execution == row["execution"]
                ]
        return {
            **(
                {"warning": warning[1]}
                if local_debug(request) and warning and warning[0] == row["execution"]
                else {}
            ),
            "execution": row["execution"],
            "diagnostics": records,
            **(
                {"display_types": registry.allowed(), "storage": app.state.persistence}
                if local_debug(request)
                else {}
            ),
            "events": [
                {
                    k: v
                    for k, v in e.items()
                    if k
                    in (
                        "type",
                        "label",
                        "started_at",
                        "ended_at",
                        "status",
                        "run_id",
                        "parent_run_id",
                        "sequence",
                    )
                }
                for e in row["events"]
            ],
            "usage": store.trace_usage(owner, id, row["execution"]),
        }

    @app.put("/api/ui")
    def save_state(request: Request, id: str, body: UIEvent):
        if registry.mode == "off":
            raise HTTPException(403, "Interactions disabled.")
        return store.save_ui(request.state.owner, id, body, registry)

    @app.post("/api/run")
    def run(request: Request, body: Turn):
        owner = request.state.owner
        store.get(owner, body.id)
        request_key = request.headers.get("idempotency-key")
        if store.distributed and not request_key:
            raise HTTPException(
                422, "Use an Idempotency-Key for distributed submissions."
            )
        if request_key is not None and (
            not 1 <= len(request_key) <= 128 or not isinstance(store, Store)
        ):
            raise HTTPException(
                422,
                "Use a 1–128 character idempotency key with SQLite or PostgreSQL metadata.",
            )
        digest = (
            hashlib.sha256(
                json.dumps(body.model_dump(), sort_keys=True).encode()
            ).hexdigest()
            if request_key
            else None
        )

        def duplicate():
            if request_key and (found := store.lookup(owner, body.id, request_key)):
                if found[1] != digest:
                    raise HTTPException(
                        409,
                        "This idempotency key was already used for a different request.",
                    )
                return {"execution": found[0]}

        if existing := duplicate():
            return existing
        if (
            production
            and body.answers is not None
            and production.authorize(request.state.principal, "approve") is not True
        ):
            raise HTTPException(403, "Approval permission required.")
        compatible = (
            request.headers.get("x-arvadio-ui") == "1.0" and registry.mode != "off"
        )
        if body.action:
            if (
                not compatible
                or not request_key
                or body.prompt is not None
                or body.files
                or body.answers is not None
                or body.regenerate
            ):
                raise HTTPException(
                    422, "Send a single confirmed action with an idempotency key."
                )
            verify(store.get(owner, body.id), body.action, registry)
            body.prompt = (
                "Submitted form "
                + body.action.component_id
                + ": "
                + json.dumps(body.action.payload, ensure_ascii=False)
            )
        files = decode(body.files)
        if (
            production
            and files
            and (
                not production.scan
                or not all(
                    production.scan(request.state.principal, f) is True for f in files
                )
            )
        ):
            raise HTTPException(422, "The document was not accepted.")
        try:
            worker = manager.submit(
                owner,
                body.id,
                body.execution,
                ui_client=compatible,
                isolated=request.headers.get("x-arvadio-sandbox") == "motion-v1",
                request_key=request_key,
                digest=digest,
                files=files,
                prompt=body.prompt,
                answers=body.answers,
                regenerate=body.regenerate,
            )
        except (SubmissionError, sqlite3.IntegrityError):
            if existing := duplicate():
                return existing
            raise
        return {"execution": worker.execution}

    @app.post("/api/stop")
    def stop(request: Request, body: Turn):
        if store.get(request.state.owner, body.id)["execution"] != body.execution:
            raise HTTPException(409, "Run changed. Refresh the chat.")
        manager.cancel(request.state.owner, body.id, body.execution)
        return {"ok": True}

    @app.get("/api/events")
    def events(request: Request, id: str, execution: str):
        owner = request.state.owner
        # An exact owner, thread and execution match was authorized at admission.
        active_stream = manager.streams.get(((owner, id), execution))
        if active_stream is None:
            store.get(owner, id)

        try:
            resume = request.headers.get("last-event-id", "0")
            local_cursor = resume.startswith("live-")
            cursor = int(resume.removeprefix("live-"))
            if not 0 <= cursor < 2**63:
                raise ValueError
        except ValueError:
            raise HTTPException(422, "Invalid event cursor.") from None

        async def stream():
            nonlocal cursor
            # Replay cursors belong either to the local feed or to the durable log.
            live = active_stream if local_cursor or not cursor else None
            if live:
                async for frame in live.read(cursor):
                    yield frame
                cursor = 0
            elif local_cursor:
                # A different replica or a finished run has only the durable log.
                cursor = 0
                yield 'id: 0\ndata: {"replace":""}\n\n'
            if isinstance(store, Store):
                ticks = 0
                while True:
                    row = await run_in_threadpool(store.get, owner, id)
                    if row["execution"] != execution:
                        yield 'data: {"done":true}\n\n'
                        return
                    frames = await run_in_threadpool(
                        store.frames, owner, id, execution, cursor
                    )
                    if not live and (
                        cursor > row.get("seq", 0)
                        or (frames and frames[0][0] > cursor + 1)
                    ):
                        cursor = row.get("seq", 0)
                        payload = json.dumps(
                            {
                                "replace": row["partial"],
                                "resync": True,
                                "events": [
                                    e
                                    for e in row["events"]
                                    if e["type"] in ("tool", "agent", "progress")
                                ],
                            }
                        )
                        yield f"id: {cursor}\ndata: {payload}\n\n"
                    elif frames:
                        for cursor, payload in frames:
                            if live and not payload.startswith('{"ui":'):
                                continue
                            if payload.startswith('{"ui":'):
                                if (
                                    request.headers.get("x-arvadio-ui") != "1.0"
                                    or registry.mode == "off"
                                ):
                                    continue
                                frame = json.loads(payload)["ui"]
                                try:
                                    registry.check_component(frame.get("component"))
                                except ValueError:
                                    continue
                                if frame["type"] == "ui.create":
                                    try:
                                        registry.parse(
                                            frame["spec"],
                                            registry.allowed(
                                                request.headers.get("x-arvadio-sandbox")
                                                == "motion-v1"
                                            ),
                                        )
                                    except (ValueError, TypeError, KeyError):
                                        continue
                            yield f"id: {cursor}\ndata: {payload}\n\n"
                        continue
                    if row["status"] != "running":
                        yield 'data: {"done":true}\n\n'
                        return
                    if ticks % 150 == 0:
                        yield ": connected\n\n"
                        if (owner, id) not in manager.active:
                            await run_in_threadpool(manager.view, owner, id)
                    ticks += 1
                    await asyncio.sleep(0.06)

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
