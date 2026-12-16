"""User-facing failure explanations. Never interpolate raw provider errors."""

import sqlite3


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


def service_hint(exc):
    if isinstance(exc, sqlite3.Error):
        return storage_error(exc)
    status = getattr(exc, "status_code", None)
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
    }:
        return "The service didn’t respond. Check your connection and the service status before trying again."
    return None


def diagnosis(exc):
    """Public code and next action, without the exception body or request."""
    if isinstance(exc, (PermissionError, sqlite3.Error)):
        return "DB01", storage_error(exc)
    kind = type(exc).__name__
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
    status = getattr(exc, "status_code", None)
    if status in (400, 422) and "tool_use_failed" in str(exc):
        return (
            "MODEL04",
            "The provider rejected a tool call (tool_use_failed). Check the tool schema. For display tools use arvadio.invoke_ui in the final graph node.",
        )
    if status in (400, 413, 422):
        return (
            "MODEL04",
            "The model rejected its input. Check the context length, tool definitions and accepted message types.",
        )
    hint = service_hint(exc)
    if hint:
        if status in (401, 403):
            return "MODEL01", hint
        if status == 429:
            return "MODEL02", hint
        if status == 404:
            return "MODEL03", hint
        return "NET01", hint
    return (
        "RUN01",
        "Check the last step in Activity. Run the same input directly against your workflow to isolate the failing step.",
    )


def diagnostics(exc):
    """Keep only stack locations, omitting paths, source lines and local values."""
    import traceback
    from pathlib import Path

    frames = traceback.extract_tb(exc.__traceback__)[-6:]
    return "\n".join(
        [
            type(exc).__name__,
            *(
                f"{Path(f.filename).name} · {f.name} · line {f.lineno}"
                for f in reversed(frames)
            ),
        ]
    )
