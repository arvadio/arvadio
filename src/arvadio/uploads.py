"""Turn-scoped documents, never written to a server path."""

from base64 import b64decode
from pathlib import PurePosixPath

from fastapi import HTTPException
from pydantic import BaseModel, Field

from . import UploadedFile

MAX_BYTES = 10 * 1024 * 1024


class Document(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    data: str


def decode(documents):
    files = []
    remaining = MAX_BYTES
    for doc in documents:
        name = PurePosixPath(doc.name.replace(chr(92), "/")).name
        if not name or name in {".", ".."} or not name.isprintable():
            raise HTTPException(422, "Choose a printable file name.")
        if len(doc.data) > 4 * ((remaining + 2) // 3):
            raise HTTPException(413, "Attach up to 10 MiB per message.")
        try:
            data = b64decode(doc.data, validate=True)
        except ValueError:
            raise HTTPException(
                422, "The upload is incomplete. Attach the file again."
            ) from None
        if not data or len(data) > remaining:
            raise HTTPException(422, "Choose nonempty files totaling at most 10 MiB.")
        remaining -= len(data)
        kind = {
            ".pdf": "application/pdf",
            ".txt": "text/plain",
            ".md": "text/markdown",
            ".csv": "text/csv",
            ".json": "application/json",
        }.get(PurePosixPath(name).suffix.lower())
        if not kind or (kind == "application/pdf" and not data.startswith(b"%PDF-")):
            raise HTTPException(
                422,
                "Choose a PDF, TXT, Markdown, CSV or JSON file with a matching extension.",
            )
        files.append(UploadedFile(name, kind, data))
    return tuple(files)


class BodyLimit:
    """Bound JSON before FastAPI buffers or parses it, including chunked bodies."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if (
            scope["type"] != "http"
            or scope.get("method") != "POST"
            or not scope["path"].startswith("/api/")
        ):
            return await self.app(scope, receive, send)
        remaining = 15 * 1024 * 1024

        async def bounded():
            nonlocal remaining
            message = await receive()
            remaining -= len(message.get("body", b""))
            if remaining < 0:
                raise HTTPException(413, "Attach up to 10 MiB per message.")
            return message

        await self.app(scope, bounded, send)
