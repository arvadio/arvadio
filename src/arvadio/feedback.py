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
