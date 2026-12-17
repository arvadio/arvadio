"""User-facing failure explanations. Never interpolate raw provider errors."""

import re
import sqlite3
import traceback
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Failure:
    status: int | None
    code: str
    tool: str
    path: str
    request_id: str
    rejected: bool

    def summary(self):
        return " · ".join(
            part
            for part in (
                f"HTTP {self.status}" if self.status else "",
                self.code,
                self.tool,
                self.path,
            )
            if part
        )


def chain(exc):
    seen = set()
    while exc is not None and id(exc) not in seen and len(seen) < 6:
        seen.add(id(exc))
        yield exc
        exc = exc.__cause__ or (None if exc.__suppress_context__ else exc.__context__)


def _message(exc):
    try:
        return str(exc)
    except Exception:  # noqa: BLE001 - a dependency may have a broken formatter
        return ""


def failure(exc):
    # Only use the immediate exception to decide whether repeating a model call is safe.
    response = getattr(exc, "response", None)
    body = getattr(exc, "body", None)
    if not isinstance(body, dict) and response is not None:
        try:
            body = response.json()
        except Exception:  # noqa: BLE001 - an SDK response may not be readable
            body = None
    body = body if isinstance(body, dict) else {}
    error = body.get("error")
    error = error if isinstance(error, dict) else {}
    status = next(
        (
            int(x)
            for x in (
                getattr(exc, "status_code", None),
                getattr(response, "status_code", None),
                error.get("status_code"),
                body.get("status_code"),
                error.get("status"),
                body.get("status"),
            )
            if isinstance(x, (str, int)) and re.fullmatch(r"[45][0-9]{2}", str(x))
        ),
        None,
    )
    code = (
        error.get("code")
        or body.get("code")
        or getattr(exc, "code", None)
        or error.get("type")
    )
    if not isinstance(code, str) or not re.fullmatch(r"[a-z][a-z0-9_]{1,55}", code):
        code = ""
    # Inspect error text for known tokens only. Never copy failed_generation or user data.
    text = " ".join(
        str(v)[:4096]
        for v in (
            error.get("message", ""),
            body.get("message", ""),
            getattr(exc, "message", ""),
            _message(exc),
        )
    ).lower()
    if any(
        part in code
        for part in (
            "secret",
            "password",
            "private",
            "token_",
            "key_",
            "gsk_",
            "sk_",
            "bearer",
            "credential",
        )
    ):
        code = ""
    if not code and "tool_use_failed" in text:
        code = "tool_use_failed"
    tool = next(
        (t for t in ("render_ui", "create_mini_app", "create_custom_app") if t in text),
        "",
    )
    path = ""
    if tool and "spec" in text:
        field = next(
            (
                k
                for k in (
                    "schema_version",
                    "principal",
                    "tenure_years",
                    "annual_interest_percent",
                    "props",
                    "children",
                )
                if k in text
            ),
            "",
        )
        path = "/spec" + ("/" + field if field else "")
        if field in {"principal", "tenure_years", "annual_interest_percent"}:
            path = "/spec/props/" + field
        if "missing" in text or "required" in text:
            path += " missing required field"
    headers = getattr(response, "headers", {}) or {}
    if not hasattr(headers, "get"):
        headers = {}
    rid = (
        getattr(exc, "request_id", None)
        or error.get("request_id")
        or body.get("request_id")
        or headers.get("x-request-id")
        or headers.get("request-id")
    )
    if not isinstance(rid, str) or not re.fullmatch(
        r"(?:req[_-][a-zA-Z0-9_-]{1,80}|[a-fA-F0-9-]{16,64})", rid
    ):
        rid = ""
    denied = (
        isinstance(exc, (ConnectionError, TimeoutError, PermissionError))
        or type(exc).__name__
        in {
            "APIConnectionError",
            "APITimeoutError",
            "ConnectError",
            "ReadTimeout",
            "ConnectTimeout",
            "RateLimitError",
            "AuthenticationError",
        }
        or any(
            word in (code + " " + text)
            for word in (
                "quota",
                "rate_limit",
                "rate limit",
                "authentication",
                "invalid_api_key",
                "unauthorized",
                "permission_denied",
            )
        )
    )
    schema_error = any(
        t in text
        for t in (
            "tool call validation",
            "tool schema",
            "function schema",
            "invalid schema",
            "invalid tool",
            "failed to call a function",
            "tool_calls",
            "tools[",
            "tool use",
            "tools are not supported",
        )
    )
    retry = not denied and (
        (status in (400, 422, None) and code == "tool_use_failed")
        or (
            status in (400, 422)
            or (status is None and isinstance(exc, (TypeError, ValueError)))
        )
        and (schema_error or bool(tool))
    )
    return Failure(status, code, tool, path, rid, retry)


def storage_error(exc):
    if isinstance(exc, PermissionError):
        return "Arvadio can’t open the chat folder. Make sure your account can read and write the folder containing the database."
    if isinstance(exc, sqlite3.ProgrammingError) and "thread" in str(exc).lower():
        return "SQLite won’t let the chat run in a background thread. In main.py, pass check_same_thread=False to sqlite3.connect() and restart the app."
    code = (getattr(exc, "sqlite_errorcode", 0) or 0) & 255
    if code in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
        return "Another process is using the database. Finish any open database edits, then try again."
    if code == sqlite3.SQLITE_FULL:
        return (
            "There’s no space left to save this chat. Free up disk space and try again."
        )
    if code in (sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_NOTADB):
        return "SQLite can’t read this database. Keep the file, check its path and restore a verified backup if needed."
    if code in (sqlite3.SQLITE_READONLY, sqlite3.SQLITE_CANTOPEN):
        return "Arvadio can’t write to the database. Check the file location and make sure the folder is writable."
    return "Arvadio couldn’t read or save chat history. Check the database path and folder permissions before trying again."


def service_hint(exc, *, details=None):
    if isinstance(exc, sqlite3.Error):
        return storage_error(exc)
    status = (details or failure(exc)).status
    if status == 401:
        return "The model service rejected the API key. Check the key in your server environment and restart the app."
    if status == 403:
        return "The service denied access. Check that your account can use the selected model or tool."
    if status == 429:
        return "The service reached a request or usage limit. Wait a moment and check your account quota before trying again."
    if status == 404:
        return "The service couldn’t find the requested resource. Check the model name and service URL."
    if isinstance(status, int) and 500 <= status < 600:
        return "The service is temporarily unavailable. Check its status and try again later."
    if isinstance(exc, (TimeoutError, ConnectionError)) or type(exc).__name__ in {
        "APIConnectionError",
        "APITimeoutError",
        "ReadTimeout",
        "ConnectTimeout",
        "WriteTimeout",
        "PoolTimeout",
        "ConnectError",
        "ReadError",
        "RemoteProtocolError",
    }:
        return "The service didn’t respond. Check your connection and the service status before trying again."
    return None


def diagnosis(exc):
    for cause in chain(exc):
        result = _diagnosis(cause)
        if result[0] != "RUN01":
            return result
    return result


def _diagnosis(exc):
    """Public code and next action, without the exception body or request."""
    if isinstance(exc, (PermissionError, sqlite3.Error)):
        return "DB01", storage_error(exc)
    kind = type(exc).__name__
    if type(exc).__module__.split(".")[0] in {
        "psycopg",
        "psycopg2",
        "pymongo",
        "asyncpg",
        "sqlalchemy",
    }:
        return (
            "DB01",
            "Database operation failed. Check connectivity, permissions and the checkpointer configuration.",
        )
    if kind == "GraphRecursionError":
        return (
            "GRAPH01",
            "The graph reached its step limit. Check the loop’s exit condition and how the last node updates state.",
        )
    if kind in {"InvalidUpdateError", "EmptyChannelError"}:
        return (
            "GRAPH02",
            "A graph node returned an invalid state update. Check its return keys and add a reducer for fields written by parallel nodes.",
        )
    if kind in {
        "ValidationError",
        "OutputParserException",
        "JSONDecodeError",
        "OutputError",
    }:
        return (
            "DATA01",
            "Check the response schema. Return an assistant message from the graph or map the runnable’s completed result to text.",
        )
    details = failure(exc)
    status = details.status
    if details.rejected:
        return (
            "MODEL04",
            "The provider rejected a tool call. Check the tool schema and wrap the final chat model with arvadio.ui(model).",
        )
    if status in (400, 413, 422):
        return (
            "MODEL04",
            "The model rejected its input. Check the context length, tool definitions and accepted message types.",
        )
    hint = service_hint(exc, details=details)
    if hint:
        if status in (401, 403):
            return "MODEL01", hint
        if status == 429:
            return "MODEL02", hint
        if status == 404:
            return "MODEL03", hint
        return "NET01", hint
    if isinstance(exc, (TypeError, ValueError, KeyError, AttributeError, IndexError)):
        return (
            "RUN01",
            "Check the failing function’s argument types, required fields and return value. Use local debug mode to find the source line.",
        )
    if isinstance(exc, ZeroDivisionError):
        return (
            "RUN01",
            "A calculation divided by zero. Check empty totals and denominators before computing ratios.",
        )
    return (
        "RUN01",
        "Check the last step in Activity. Run the same input directly against your workflow to isolate the failing step.",
    )


DIAGNOSTIC_WORDS = frozenset(
    """
a an the is was not found missing required unexpected invalid bad unsupported unknown
field value key type argument parameter property properties input output expected
received string integer float boolean object number list dict array must be none
empty too many few large small length limit exceeded maximum minimum validation
failed schema error model response request call tool function arguments did match
spec render_ui schema_version timeout timed out database locked table column no such
file directory permission denied network connection refused closed reset server
unavailable upstream service provider parsing parse format json graph node state
update operation division by zero index range to load read write save open stream
interrupted result returned internal configuration mismatch at http status
""".split()  # noqa: SIM905
)


def safe_message(exc):
    # Exception messages may consist entirely of a prompt. Preserve diagnostic
    # vocabulary only, including for unknown SDKs, even on a debug server.
    words = re.findall(r"[a-zA-Z_]+|[^a-zA-Z_\s]+", _message(exc)[:300])
    result = []
    for word in words:
        if word.lower() in DIAGNOSTIC_WORDS:
            result.append(word)
        elif not result or result[-1] != "[redacted]":
            result.append("[redacted]")
    return " ".join(result) or "No message"


def diagnostics(exc):
    lines = []
    for cause in chain(exc):
        details = failure(cause)
        origin = type(cause).__module__.split(".")[0]
        lines.append(f"{origin} · {type(cause).__name__} · {safe_message(cause)}")
        if details.summary():
            lines.append(details.summary())
        if details.request_id:
            lines.append("Request ID " + details.request_id)
        for frame in reversed(traceback.extract_tb(cause.__traceback__)[-8:]):
            lines.append(
                f"{Path(frame.filename).name} · {frame.name} · line {frame.lineno}"
            )
    return "\n".join(lines)


def debug_record(code, severity, stage, outcome, detail, execution, exc=None):
    """Allowlisted fields for the owner-only development trace."""
    from time import time

    from . import __version__

    record = {
        "time": time(),
        "code": code,
        "severity": severity,
        "stage": stage,
        "outcome": outcome,
        "detail": detail[:2048],
        "run_id": execution,
        "retry_safe": None,
        "versions": {"arvadio": __version__},
        "help_url": "https://arvadio.github.io/errors/",
    }
    if exc is not None:
        causes = list(chain(exc))
        info = failure(causes[-1])
        record.update(
            exception_type=type(exc).__name__,
            causes=[type(c).__name__ for c in causes],
            http_status=info.status,
            provider_code=info.code or None,
            request_id=info.request_id or None,
            fixes=[diagnosis(exc)[1]] if severity == "error" else [],
        )
    return record
