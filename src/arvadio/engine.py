"""Thread lifecycle and checkpoint reconciliation, independent of the HTTP layer."""

import json
import logging
from collections import deque
from contextlib import ExitStack
from contextvars import copy_context
from hashlib import sha256
from threading import Event, Thread
from time import monotonic, time
from uuid import uuid4

from filelock import Timeout
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage
from langgraph.errors import GraphDrained
from langgraph.pregel import Pregel
from langgraph.runtime import RunControl
from langgraph.types import Command

from ._stream import LiveStream, Snapshots
from .activity import Activity
from .adapters import (
    graph_stream,
    on_loop,
    reached_limit,
    runnable_stream,
    transcript,
    visible,
)
from .feedback import chain, debug_record, diagnosis, diagnostics, failure
from .policy import current_principal
from .store import JSONStore, Store

log = logging.getLogger("arvadio")


class SubmissionError(ValueError):
    """Safe to display to the owner who submitted the request."""


class OutputError(TypeError):
    """Missing public response."""


class Manager:
    def __init__(
        self,
        agent,
        path=":memory:",
        *,
        production=None,
        names=None,
        stream=True,
        stream_nodes=None,
        title_model=None,
        details=False,
        redact=None,
        debug=False,
        limit=3,
        max_chars=16000,
        rate=30,
        allow_regenerate=False,
        async_loop=None,
        max_workers=32,
        file_mapper=None,
        input_mapper=None,
        output_mapper=None,
        context=None,
        history_mapper=None,
    ):
        self.production = production
        self.draining = False
        self.agent = agent
        self.graph = isinstance(agent, Pregel)
        self.saved = self.graph and bool(agent.checkpointer)
        if str(path).startswith(("postgresql://", "postgres://")):
            from ._postgres import Postgres

            self.store = Postgres(path, production)
        else:
            self.store = JSONStore(path) if str(path).endswith(".json") else Store(path)
        if isinstance(self.store, Store):
            self.store.hide_deleted_checkpoints = self.saved
        self.names, self.stream, self.title_model = names or {}, stream, title_model
        self.details, self.redact, self.debug = details, redact, debug
        self.limit, self.max_chars, self.rate = limit, max_chars, rate
        self.stream_nodes = frozenset(stream_nodes or [])
        self.allow_regenerate = allow_regenerate
        self.file_mapper = file_mapper
        self.input_mapper = input_mapper
        self.output_mapper = output_mapper
        self.context = context
        self.history_mapper = history_mapper
        self.loop = async_loop
        self.max_workers = max_workers
        self.active = {}
        self.requests = {}
        self.errors = {}
        self.warnings = {}
        self.diagnostics = deque(maxlen=128)
        self.live_history = {}
        self.streams = {}

    def messages(self, values):
        if self.history_mapper is None:
            return transcript(values)
        output = []
        for role, text in self.history_mapper(values):
            if role not in ("user", "assistant") or not isinstance(text, str):
                raise OutputError("Invalid chat history.")
            output.append([role, text])
        return output

    def state(self, tid):
        if self.saved:
            return self.snapshot({"configurable": {"thread_id": tid}})

    def snapshot(self, config):
        if self.loop is not None:
            return on_loop(self.loop, self.agent.aget_state(config))
        return self.agent.get_state(config)

    def replay_point(self, snap):
        # Only a single final node immediately following a human turn is eligible.
        if not snap or snap.next or not snap.parent_config:
            return None
        parent = self.snapshot(snap.parent_config)
        messages = parent.values.get("messages", [])
        if (
            len(parent.next) == 1
            and not parent.interrupts
            and messages
            and isinstance(messages[-1], HumanMessage)
            and transcript(parent.values) == transcript(snap.values)[:-1]
        ):
            return parent.config["configurable"]["checkpoint_id"]
        return None

    def view(self, owner, tid, *, leased=False):
        with self.store.lock:
            row = self.store.get(owner, tid)
            if self.store.distributed and row["status"] == "running":
                if self.saved:
                    snap = self.state(tid)
                    if snap:
                        row["history"] = self.messages(snap.values)
                return row, (), False
            if (owner, tid) in self.active and row["status"] == "running":
                row["history"], row["draft"] = self.live_history[owner, tid]
                return row, (), False
            if row["status"] == "running" and not leased:
                lease = self.store.lease(tid)
                if lease is not None:
                    try:
                        with lease:
                            return self.view(owner, tid, leased=True)
                    except Timeout:
                        row["remote"] = True
                        return row, (), False
            snap = self.state(tid)
            waiting = snap.interrupts if snap else ()
            pending = bool(snap and snap.next)
            status = row["status"]
            if waiting:
                status = "waiting"
            elif pending and status not in ("failed", "cancelled", "timed_out"):
                status = "paused"
            elif status in ("running", "waiting", "paused"):
                status = (
                    "completed"
                    if snap
                    and snap.created_at
                    and snap.config["configurable"].get("checkpoint_id")
                    != row.get("before")
                    else "interrupted"
                )
            if status != row["status"]:
                if self.store.distributed and not leased:
                    # Re-read under the admission lock before persisting checkpoint state.
                    with self.store.lease(tid):
                        return self.view(owner, tid, leased=True)
                self.store.update(
                    owner,
                    tid,
                    status=status,
                    partial="" if status == "completed" else row["partial"],
                )
                row = self.store.get(owner, tid)
            if snap:
                row["history"] = self.messages(snap.values)
            if self.graph and self.allow_regenerate and row["status"] == "completed":
                row["replay"] = self.replay_point(snap)
            return row, waiting, pending

    def reconcile(self):
        if self.store.distributed:
            return
        if isinstance(self.store, Store):
            with self.store.lock:
                rows = self.store.db.execute(
                    "SELECT owner,id FROM chats WHERE json_extract(data,'$.status')='running'"
                ).fetchall()
            for key in rows:
                self.view(*key)

    def cancel(self, owner, tid, execution):
        with self.store.lock:
            if isinstance(self.store, Store):
                self.store.request_stop(owner, tid, execution)
            if (
                self.store.get(owner, tid)["execution"] == execution
                and (owner, tid) in self.active
            ):
                self.active[owner, tid].request_drain("Cancelled by user")

    def submit(
        self,
        owner,
        tid,
        expected,
        *,
        prompt=None,
        answers=None,
        regenerate=False,
        files=(),
        ui_client=False,
        isolated=False,
        request_key=None,
        digest=None,
    ):
        if self.draining:
            raise SubmissionError("Server is draining. Retry after restart.")
        if files and (
            not self.file_mapper or answers is not None or regenerate or prompt is None
        ):
            raise SubmissionError(
                "Attach files to a new question in an app with file_mapper enabled."
            )
        key = owner, tid
        with self.store.lock, ExitStack() as guard:
            self.store.get(*key)
            lease = self.store.lease(tid)
            if lease is not None:
                try:
                    guard.enter_context(lease)
                except Timeout as exc:
                    raise SubmissionError(
                        "Another worker is running this conversation."
                    ) from exc
            if len(self.active) >= self.max_workers:
                raise SubmissionError("All workers are busy. Try again shortly.")
            row, waiting, pending = self.view(*key, leased=True)
            if (
                row["status"] == "running"
                or key in self.active
                or row["execution"] != expected
            ):
                raise SubmissionError(
                    "This task has already changed. Refresh the conversation."
                )
            if sum(o == owner for o, t in self.active) >= self.limit:
                raise SubmissionError("Wait for another conversation to finish.")
            now = monotonic()
            times = [t for t in self.requests.get(owner, []) if now - t < 60]
            if len(times) >= self.rate:
                raise SubmissionError("Too many requests. Try again in a minute.")
            replay = None
            if regenerate:
                if (
                    not self.allow_regenerate
                    or row["status"] != "completed"
                    or not row["history"]
                ):
                    raise SubmissionError("Cannot regenerate this response.")
                if self.graph:
                    replay = row.get("replay")
                    if not replay:
                        raise SubmissionError(
                            "No eligible checkpoint for regeneration."
                        )
                prompt = row["history"][-2][1]
                row["history"] = row["history"][:-2]
            version = (
                self.production.graph_version if self.production else "development"
            )
            if self.production and row.get("graph_version", version) != version:
                raise SubmissionError(
                    "Graph version changed. Migrate this conversation before continuing."
                )
            if (
                self.production
                and waiting
                and time() - row.get("waiting_since", 0)
                > self.production.approval_seconds
            ):
                raise SubmissionError("Approval expired. Request a new review.")
            if replay:
                data = None
            elif waiting:
                if (
                    prompt is not None
                    or not isinstance(answers, dict)
                    or set(answers) != {i.id for i in waiting}
                ):
                    raise SubmissionError("Answer each pending question.")
                data = Command(resume=answers)
            elif pending:
                if prompt is not None or answers is not None:
                    raise SubmissionError("Continue the pending checkpoint first.")
                data = None
            else:
                if (
                    answers is not None
                    or not isinstance(prompt, str)
                    or not prompt.strip()
                    or len(prompt) > self.max_chars
                ):
                    raise SubmissionError("Enter a message within the size limit.")
                data = (
                    {"messages": [HumanMessage(content=prompt)]}
                    if self.graph
                    else prompt
                )
            snap = self.state(tid)
            before = (
                snap.config["configurable"].get("checkpoint_id")
                if snap and snap.created_at
                else None
            )
            execution = uuid4().hex
            stop = RunControl()
            tenant = (
                sha256(current_principal().tenant.encode()).hexdigest()
                if self.production
                else owner
            )
            decision = (
                sha256(json.dumps(answers, sort_keys=True).encode()).hexdigest()
                if answers
                else None
            )
            extra = {}
            if isinstance(self.store, Store):
                extra["admission"] = (
                    tenant,
                    self.production.tenant_limit if self.production else self.limit,
                    request_key,
                    digest,
                    decision,
                    self.max_workers,
                    self.limit,
                    self.rate,
                )
            if self.store.distributed:
                from ._ui.capabilities import client_types

                user = current_principal()
                extra["job"] = {
                    "tenant": user.tenant,
                    "subject": user.subject,
                    "prompt": prompt,
                    "answers": answers,
                    "ui": ui_client,
                    "isolated": isolated,
                    "types": sorted(client_types.get())
                    if client_types.get() is not None
                    else None,
                }
            self.errors.pop(key, None)
            self.warnings.pop(key, None)
            self.store.update(
                *key,
                **extra,
                graph_version=version,
                status="running",
                execution=execution,
                events=[],
                partial="",
                limited=False,
                error="",
                error_code="",
                hint="",
                before=before,
                continuation=prompt is None,
            )
            if self.store.distributed:
                from types import SimpleNamespace

                return SimpleNamespace(execution=execution)
            self.live_history[key] = (row["history"], prompt)
            self.active[key] = stop
            if self.stream:
                self.streams[key, execution] = LiveStream()
            if len(self.requests) > 1024:
                self.requests = {
                    o: v for o, v in self.requests.items() if v[-1] > now - 60
                }
            self.requests[owner] = times + [now]
            worker_guard = guard.pop_all()
            worker = Thread(
                target=copy_context().run,
                args=(
                    self.run,
                    key,
                    execution,
                    data,
                    row,
                    stop,
                    replay,
                    worker_guard,
                    files,
                    prompt if ui_client else None,
                    isolated,
                ),
                daemon=True,
            )
            worker.execution = execution
            try:
                worker.start()
            except RuntimeError:
                worker_guard.close()
                if self.active.get(key) is stop:
                    self.active.pop(key, None)
                self.live_history.pop(key, None)
                if stream := self.streams.pop((key, execution), None):
                    stream.publish()
                self.store.update(
                    *key,
                    status="failed",
                    hint="Worker unavailable. Check the server capacity.",
                )
                raise
            return worker

    def run(
        self,
        key,
        execution,
        data,
        row,
        stop,
        replay,
        guard,
        files,
        ui_prompt=None,
        isolated=False,
        fence=None,
    ):
        _owner, tid = key
        finished = Event()
        expired = Event()
        started = monotonic()

        def monitor():
            while not finished.wait(0.5):
                if (
                    self.production
                    and monotonic() - started >= self.production.timeout_seconds
                ):
                    expired.set()
                    stop.request_drain("Run deadline reached")
                    return
                if isinstance(self.store, Store):
                    try:
                        if self.store.heartbeat(
                            *key, execution, *([fence] if fence else [])
                        ):
                            stop.request_drain("Cancellation requested")
                            return
                    except Exception as exc:  # noqa: BLE001 - drain if the lease is unavailable
                        log.error(
                            "DB01 · Run %s · heartbeat · %s%s",
                            execution[:10],
                            type(exc).__name__,
                            "\n" + diagnostics(exc) if self.debug else "",
                        )
                        stop.request_drain("Storage unavailable")
                        return

        if self.production or (
            isinstance(self.store, Store) and self.store.path != ":memory:"
        ):
            Thread(target=monitor, daemon=True).start()

        live = self.streams.get((key, execution))

        def update(**changes):
            if live and "events" in changes:
                live.publish(events=changes["events"])
            if expired.is_set() and "status" in changes:
                changes.update(
                    status="timed_out",
                    hint="Run deadline exceeded. Check side effects before retrying.",
                    error_code="NET01",
                )
            if "status" in changes and isinstance(self.store, Store):
                changes["usage"] = activity.usage.copy()
            if fence:
                changes["fence"] = fence
            self.store.update(*key, **changes)
            if self.production and self.production.observe and "status" in changes:
                try:
                    self.production.observe(
                        {
                            "run": execution,
                            "owner": _owner,
                            "status": changes["status"],
                            "seconds": monotonic() - started,
                            "thread": tid,
                            "usage": activity.usage.copy(),
                        }
                    )
                except Exception as exc:  # noqa: BLE001 - optional observer
                    log.warning(
                        "Run %s · observer unavailable · %s%s",
                        execution[:10],
                        type(exc).__name__,
                        "\n" + diagnostics(exc) if self.debug else "",
                    )

        activity = Activity(
            lambda events: update(events=events), self.names, self.details, self.redact
        )
        if self.production:
            activity.configure(self.production, current_principal())
        config = {
            "configurable": {"thread_id": tid},
            "metadata": {"thread_id": tid},
            "callbacks": [activity],
        }
        if replay:
            config["configurable"]["checkpoint_id"] = replay
        snapshots = Snapshots(lambda text: update(partial=text))

        first_text = last_text = None
        longest_gap = fragments = characters = 0

        def publish_partial(content, node=None):
            nonlocal first_text, last_text, longest_gap, fragments, characters
            if len(content) == characters:
                return
            characters = len(content)
            if self.debug:
                now = monotonic()
                if last_text is None:
                    first_text = now
                else:
                    longest_gap = max(longest_gap, now - last_text)
                last_text = now
                fragments += 1
            if live:
                live.publish(content=content, node=node if self.details else None)
            snapshots.append(content)

        from ._ui import model as widgets

        def progress(note, status="completed"):
            rid = uuid4().hex
            activity.start("progress", note, rid)
            activity.end(rid, status)

        sandbox = bool(ui_prompt and isolated)
        ui_handled = False

        def diagnostic(code, severity, stage, outcome, detail, exc=None):
            if self.debug:
                record = debug_record(
                    code, severity, stage, outcome, detail, execution, exc
                )
                with self.store.lock:
                    self.diagnostics.append((key, execution, record))

        def stream_summary(outcome):
            if not self.debug or not self.stream:
                return
            timing = "No visible text received."
            if first_text is not None:
                timing = f"First text {(first_text - started) * 1000:.1f} ms. Last text {(last_text - started) * 1000:.1f} ms."
                if fragments > 1:
                    timing += f" Longest gap {longest_gap * 1000:.1f} ms."
            diagnostic(
                "STREAM",
                "info",
                "server stream",
                outcome,
                f"{fragments} visible chunks · {characters} characters. {timing} "
                f"Output limit reported: {'yes' if limited else 'no'}. "
                "Measured at the server. Provider internals and browser paint unavailable.",
            )

        def warning_trace(detail, exc=None):
            if exc is None:
                diagnostic("UI02", "info", "binding", "skipped", detail)
            else:
                diagnostic(
                    "UI01", "warning", "display", "fallback requested", detail, exc
                )
            self.warnings[key] = (execution, detail)

        def record_limit():
            nonlocal limited
            limited = True

        token = None
        results = []
        ui = None
        limited = False
        partial = ""
        history = row["history"]
        stage = "input mapping"
        info = {"thread_id": tid, "execution_id": execution}
        log.info("Started workflow", extra=info)
        try:
            if self.production:
                config["recursion_limit"] = self.production.recursion_limit
            agent = self.agent
            display = self.registry.display if ui_prompt else None
            explicit = display and display.intent != "auto"
            if (
                ui_prompt
                and explicit
                and not widgets.relevant(ui_prompt, self.registry)
            ):
                ui_prompt = None

                if self.debug:
                    diagnostic(
                        "UI02",
                        "info",
                        "routing",
                        "text only",
                        "Display intent policy declined this turn.",
                    )
            token = widgets.runtime.set(
                widgets.RunUI(
                    self.registry if ui_prompt else widgets.disabled,
                    sandbox,
                    progress,
                    self.debug,
                    execution,
                    warning_trace,
                    stop,
                    record_limit,
                )
            )
            if ui_prompt:
                if widgets.prebound(agent):
                    isolated = sandbox
                    ui = widgets
                elif (
                    explicit or widgets.relevant(ui_prompt, self.registry)
                ) and self.registry.allowed(isolated):
                    ui = widgets
            if files and self.graph:
                data = self.file_mapper(data["messages"][0].content, files)
            elif self.input_mapper and isinstance(data, dict):
                data = self.input_mapper(data["messages"][0].content)
            if self.graph:
                stage = "graph execution"
                values = {}
                for event in graph_stream(
                    self.agent, data, config, stop, self.loop, self.context
                ):
                    kind, part = event["type"], event["data"]
                    if kind == "values" and not event["ns"]:
                        values = part
                        if event.get("interrupts") and not self.saved:
                            raise SubmissionError("Interrupt requires a checkpointer")
                    elif kind == "messages" and self.stream:
                        msg, meta = part
                        if (
                            isinstance(msg, AIMessage)
                            and not widgets.ui_call(msg)
                            and visible(msg)
                            and (
                                not self.stream_nodes
                                or meta.get("langgraph_node") in self.stream_nodes
                            )
                            and "nostream" not in meta.get("tags", [])
                        ):
                            partial += visible(msg)
                            publish_partial(partial, meta.get("langgraph_node"))
                    elif (
                        kind == "custom"
                        and isinstance(part, dict)
                        and part.get("type") == "status"
                        and isinstance(part.get("message"), str)
                    ):
                        rid = uuid4().hex
                        activity.start("progress", part["message"], rid)
                        activity.end(rid)
                    if stop.drain_requested:
                        break
                stage = "checkpoint read"
                snap = self.state(tid)
                stage = "history mapping"
                final_state = snap.values if snap else values
                messages = self.messages(final_state)
                if (
                    isinstance(final_state, dict)
                    and final_state.get("messages")
                    and not self.history_mapper
                ):
                    limited = limited or reached_limit(final_state["messages"][-1])
                if (
                    ui_prompt
                    and isinstance(final_state, dict)
                    and messages
                    and messages[-1][0] == "assistant"
                ):
                    for reply in reversed(final_state.get("messages", []) or []):
                        if isinstance(reply, HumanMessage):
                            break
                        if isinstance(reply, AIMessage):
                            ui_handled = widgets.render_message(
                                reply,
                                self.registry,
                                sandbox,
                                execution,
                                len(messages) - 1 + (0 if self.saved else len(history)),
                                results,
                            )
                            break
                if not self.saved:
                    history = history + messages
                status = (
                    "waiting"
                    if snap and snap.interrupts
                    else "paused"
                    if snap and snap.next
                    else "completed"
                )
                if (
                    status == "completed"
                    and not stop.drain_requested
                    and (not messages or messages[-1][0] != "assistant")
                ):
                    raise OutputError("Expected an assistant message")
            else:
                prompt = data
                if files:
                    data = self.file_mapper(prompt, files)
                elif self.input_mapper:
                    data = self.input_mapper(prompt)
                stage = "model or runnable stream"
                prepared = None
                if ui and ui.direct(self.agent) and not self.output_mapper:
                    prepared = ui.prepare(
                        self.agent, data, self.registry, isolated, ui_prompt
                    )
                chunks = (
                    ui.stream(
                        prepared,
                        config,
                        self.registry,
                        execution,
                        len(history) + 1,
                        results,
                        stop,
                        fallback=(self.agent, data),
                    )
                    if prepared
                    else runnable_stream(agent, data, config, self.output_mapper)
                )
                aggregate = None
                for chunk in chunks:
                    if ui_prompt and isinstance(chunk, AIMessage):
                        if isinstance(aggregate, AIMessageChunk) and isinstance(
                            chunk, AIMessageChunk
                        ):
                            aggregate += chunk
                        else:
                            aggregate = chunk
                    limited = limited or reached_limit(chunk)
                    partial += (
                        str(chunk.text)
                        if isinstance(chunk, AIMessage) and widgets.ui_call(chunk)
                        else visible(chunk)
                    )
                    if self.stream:
                        publish_partial(partial)
                    if stop.drain_requested:
                        break
                if aggregate is not None:
                    ui_handled = widgets.render_message(
                        aggregate,
                        self.registry,
                        sandbox,
                        execution,
                        len(history) + 1,
                        results,
                    )
                    if ui_handled and not partial:
                        partial = visible(aggregate)
                if not partial and not stop.drain_requested:
                    raise OutputError("Unsupported output")
                messages = history + [["user", prompt], ["assistant", partial]]
                if not stop.drain_requested:
                    history = messages
                status = "completed"
            if (
                ui
                and status == "completed"
                and not stop.drain_requested
                and not results
                and not ui_handled
                and not ui.direct(self.agent)
                and self.registry.model is not None
            ):
                try:
                    project = (
                        self.registry.display.project if self.registry.display else None
                    )
                    answer = messages[-1][1]
                    prepared = None
                    if project:
                        projected = project(ui_prompt, answer)
                        if (
                            not isinstance(projected, str)
                            or not projected.strip()
                            or len(projected) > 6000
                        ):
                            note = "UI03 · Display skipped. Return a nonempty string up to 6,000 characters from Display.project. No projected data was sent."
                            progress(note, "warning")
                            diagnostic("UI03", "warning", "projection", "skipped", note)
                            projected = None
                        else:
                            diagnostic(
                                "UI03",
                                "info",
                                "projection",
                                "prepared",
                                f"Display.project supplied {len(projected)} characters. No automatic excerpts added.",
                            )
                    else:
                        projected = [
                            HumanMessage(content=ui_prompt[:2000]),
                            AIMessage(content=answer[:4000]),
                        ]
                        truncated = len(ui_prompt) > 2000 or len(answer) > 4000
                        if truncated:
                            progress(
                                "UI03 · The display model received excerpts. Use Display.project to supply complete, approved data.",
                                "warning",
                            )
                        diagnostic(
                            "UI03",
                            "warning" if truncated else "info",
                            "projection",
                            "truncated" if truncated else "prepared",
                            f"Prompt {min(len(ui_prompt), 2000)}/{len(ui_prompt)} and answer {min(len(answer), 4000)}/{len(answer)} characters. No tool records added.",
                        )
                    if projected is not None:
                        prepared = ui.prepare(
                            self.registry.model,
                            projected,
                            self.registry,
                            isolated,
                            ui_prompt,
                        )
                    if prepared:
                        for _ in ui.stream(
                            prepared,
                            config,
                            self.registry,
                            execution,
                            len(messages if self.saved else history) - 1,
                            results,
                            stop,
                        ):
                            pass
                except Exception as exc:  # noqa: BLE001 - optional rendering must preserve a successful workflow
                    widgets.report(exc)
            if stop.drain_requested:
                status = "cancelled"
            if status == "completed" and not row["titled"] and messages:
                title = messages[0][1][:60]
                if self.title_model and not row["edited"]:
                    try:
                        title = (
                            visible(
                                self.title_model.invoke(
                                    title + "\n" + messages[-1][1][:160]
                                )
                            ).strip()[:100]
                            or title
                        )
                    except Exception as exc:  # noqa: BLE001 - optional title model
                        note = f"Run {execution[:10]} · Title generation · {type(exc).__name__} · Using first message"
                        progress(note, "warning")
                        log.warning(
                            "%s%s",
                            note,
                            "\n" + diagnostics(exc) if self.debug else "",
                            extra=info,
                        )
                with self.store.lock:
                    if not self.store.get(*key)["edited"]:
                        update(title=title, titled=True)
            if limited:
                note = f"Run {execution[:10]} · Model output limit reached. Shorten the request or raise the model output budget."
                progress(note, "warning")
                log.warning("%s", note, extra=info)
            stage = "save response"
            # Flush the throttled tail before completion clears partial text.
            snapshots.flush()
            additions = {}
            if (
                status == "completed"
                and isinstance(self.store, Store)
                and (results or row.get("surfaces"))
            ):
                position = len(messages if self.saved else history) - 1
                items = [
                    a
                    for a in self.store.get(*key).get("surfaces", [])
                    if a["index"] < position
                ]
                if results:
                    item = results[0]
                    event = {
                        "schema_version": "1.0",
                        "message_id": "m" + execution,
                        "component_id": item["spec"]["id"],
                        **(
                            {"component": item["component"]}
                            if "component" in item
                            else {}
                        ),
                    }
                    items.append(item)
                    additions["ui_event"] = [
                        {**event, "type": "ui.create", "spec": item["spec"]},
                        {**event, "type": "ui.complete"},
                    ]
                additions["surfaces"] = items[-24:]
            stream_summary(status)
            update(
                **additions,
                status=status,
                partial="" if status == "completed" else partial,
                limited=limited,
                history=[] if self.saved else history,
            )
        except Exception as failure_cause:  # noqa: BLE001 - isolate framework and user errors
            exc = failure_cause
            try:
                snapshots.flush()
            except Exception as write_error:  # noqa: BLE001 - report the storage failure
                stage = "stream persistence"
                exc = write_error
            if isinstance(exc, GraphDrained):
                update(status="cancelled", partial=partial)
                return
            code, hint = diagnosis(exc)
            if isinstance(exc, SubmissionError):
                hint = str(exc)
            if code == "RUN01" and any(
                e["type"] == "tool" and e["status"] == "failed"
                for e in activity.events.values()
            ):
                code = "TOOL01"
                hint = "A tool failed. Check its inputs and service permissions. Verify whether it changed anything before you retry."
            if code == "TOOL01":
                stage = "tool execution"
            elif code == "DB01":
                stage = "storage or checkpoint"
            elif any(
                e["type"] == "model" and e["status"] == "failed"
                for e in activity.events.values()
            ):
                stage = "model invocation or streaming"
            cause = list(chain(exc))[-1]
            summary = failure(cause).summary()
            message = " · ".join(
                x
                for x in (
                    code,
                    "Run " + execution[:10],
                    stage,
                    type(cause).__name__,
                    summary,
                    hint,
                )
                if x
            )
            progress(message, "failed")
            detail = diagnostics(exc) if self.debug else ""
            log.error(
                "%s%s",
                message,
                "\n" + detail if detail else "",
                extra=info,
            )
            if self.debug:
                self.errors[key] = exc
                diagnostic(code, "error", stage, "failed", detail, exc)
            stream_summary("failed")
            update(
                status="failed",
                hint=hint,
                error_code=code,
                error=detail,
                partial=partial,
            )
        finally:
            if token is not None:
                widgets.runtime.reset(token)
            finished.set()
            with self.store.lock:
                if self.active.get(key) is stop:
                    self.active.pop(key, None)
                self.live_history.pop(key, None)
                if stream := self.streams.pop((key, execution), None):
                    stream.publish()
                guard.close()
