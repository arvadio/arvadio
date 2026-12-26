"""Execution-local SSE fan-out. Durable storage remains the cross-process fallback."""

import asyncio
import json
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from threading import Lock
from time import monotonic

# At most one in-flight snapshot per execution. New text replaces only the
# pending cumulative snapshot, never an individual live event.
_writers = ThreadPoolExecutor(max_workers=4, thread_name_prefix="arvadio-snapshot")


class Snapshots:
    def __init__(self, write):
        self.write = write
        self.future = None
        self.pending = None
        self.last = 0.0

    def append(self, text):
        self.pending = text
        if self.future is not None and not self.future.done():
            return
        now = monotonic()
        if now - self.last < 0.05:
            return
        self.join()
        self.last = now
        self.future = _writers.submit(copy_context().run, self.write, text)
        self.pending = None

    def join(self):
        if self.future is not None:
            task, self.future = self.future, None
            task.result()

    def flush(self):
        self.join()
        if self.pending is not None:
            text, self.pending = self.pending, None
            self.write(text)


class LiveStream:
    def __init__(self):
        self.lock = Lock()
        self.subscribers = {}
        self.scheduled = set()
        self.frames = deque(maxlen=256)
        self.sequence = 0
        self.text = ""
        self.events = []
        self.done = False

    def publish(self, *, content=None, events=None, node=None):
        with self.lock:
            if self.done:
                return
            if events is not None:
                self.events = [
                    e.copy()
                    for e in events
                    if e["type"] in ("tool", "agent", "progress")
                ]
                payload = {"events": self.events}
            elif content is not None:
                if len(content) == len(self.text):
                    return
                # The producer only appends native deltas to the run's transcript.
                payload = {"delta": content[len(self.text) :]}
                self.text = content
                if node is not None:
                    payload["node"] = node
            else:
                self.done = True
                payload = None
            if payload is not None:
                self.sequence += 1
                self.frames.append((self.sequence, json.dumps(payload)))
            for event, loop in tuple(self.subscribers.items()):
                # Queue at most one wake-up per reader. Frames remain ordered
                # independently of how often the event loop can run.
                if event in self.scheduled:
                    continue
                self.scheduled.add(event)
                try:
                    loop.call_soon_threadsafe(self._wake, event)
                except RuntimeError:
                    # A browser worker can shut down between publish and wake.
                    self.scheduled.discard(event)
                    if not loop.is_closed():
                        raise
                    self.subscribers.pop(event, None)

    def _wake(self, event):
        with self.lock:
            self.scheduled.discard(event)
        event.set()

    async def read(self, after):
        cursor = after
        changed = asyncio.Event()
        with self.lock:
            self.subscribers[changed] = asyncio.get_running_loop()
        try:
            while True:
                changed.clear()
                with self.lock:
                    end = self.sequence
                    done = self.done
                    if cursor > end or cursor < end - len(self.frames):
                        batch = [
                            (
                                end,
                                json.dumps(
                                    {
                                        "resync": True,
                                        "replace": self.text,
                                        "events": self.events,
                                    }
                                ),
                            )
                        ]
                    else:
                        batch = [frame for frame in self.frames if frame[0] > cursor]
                for cursor, payload in batch:
                    yield f"id: live-{cursor}\ndata: {payload}\n\n"
                if done:
                    return
                try:
                    await asyncio.wait_for(changed.wait(), 10)
                except TimeoutError:
                    yield ": connected\n\n"
        finally:
            with self.lock:
                self.subscribers.pop(changed, None)
                self.scheduled.discard(changed)
