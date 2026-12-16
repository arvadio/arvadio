"""Deployment policy. Identity comes exclusively from the host application."""

from __future__ import annotations

import json
from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass
from hashlib import sha256
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from starlette.requests import Request

    from . import UploadedFile


@dataclass(frozen=True, slots=True)
class Principal:
    tenant: str
    subject: str
    roles: frozenset[str] = frozenset()

    def __post_init__(self):
        if not all(
            isinstance(v, str) and v.strip() for v in (self.tenant, self.subject)
        ):
            raise ValueError("Missing tenant or subject.")
        if not isinstance(self.roles, frozenset) or not all(
            isinstance(r, str) for r in self.roles
        ):
            raise ValueError("Supply roles as a frozenset of strings.")

    @property
    def owner(self) -> str:
        return sha256(json.dumps([self.tenant, self.subject]).encode()).hexdigest()


_current: ContextVar[Principal] = ContextVar("arvadio_principal")


def current_principal() -> Principal:
    """Available inside authenticated requests, workflow nodes and tools."""
    return _current.get()


@dataclass(frozen=True, slots=True)
class Production:
    """Explicit fail-closed profile for a TLS-terminated ASGI service."""

    authenticate: Callable[[Request], Principal | None]
    authorize: Callable[[Principal, str], bool]
    graph_version: str
    timeout_seconds: int = 300
    approval_seconds: int = 900
    tenant_limit: int = 8
    recursion_limit: int = 25
    max_tools: int = 16
    max_model_calls: int = 16
    max_tokens: int = 32000
    scan: Callable[[Principal, UploadedFile], bool] | None = None
    ready: Callable[[], bool] | None = None
    observe: Callable[[dict], None] | None = None
    purge: Callable[[Principal, str], None] | None = None

    resolve: Callable[[str, str], Principal | None] | None = None
    worker_mode: str = "both"
    lease_seconds: int = 15
    max_attempts: int = 1

    def __post_init__(self):
        if (
            self.worker_mode not in ("api", "worker", "both")
            or type(self.lease_seconds) is not int
            or self.lease_seconds < 3
            or type(self.max_attempts) is not int
            or not 1 <= self.max_attempts <= 5
        ):
            raise ValueError(
                "Use worker_mode api, worker or both, lease_seconds >= 3 and max_attempts 1–5."
            )
        if (
            not callable(self.authenticate)
            or not callable(self.authorize)
            or not self.graph_version.strip()
        ):
            raise ValueError(
                "Production requires authentication, authorization and a graph version."
            )
        if not all(
            type(n) is int and n > 0
            for n in (
                self.timeout_seconds,
                self.approval_seconds,
                self.tenant_limit,
                self.recursion_limit,
                self.max_tools,
                self.max_model_calls,
                self.max_tokens,
            )
        ):
            raise ValueError("Use positive integer deployment limits.")
        if any(
            h is not None and not callable(h)
            for h in (self.scan, self.ready, self.observe, self.purge, self.resolve)
        ):
            raise TypeError("Deployment hooks must be callable.")


def oidc_identity(
    issuer: str, audience: str, jwks_url: str, *, tenant_claim: str = "tenant_id"
):
    """Verify RS256 access tokens using a fixed issuer, audience and JWKS endpoint."""
    import jwt

    if (
        not issuer.startswith("https://")
        or not jwks_url.startswith("https://")
        or not audience
    ):
        raise ValueError("Set an HTTPS issuer, HTTPS JWKS endpoint and audience.")
    keys = jwt.PyJWKClient(jwks_url, timeout=5)

    def authenticate(request: Request) -> Principal | None:
        header = request.headers.get("authorization", "")
        if not header.startswith("Bearer "):
            return None
        token = header[7:]
        claims = jwt.decode(
            token,
            keys.get_signing_key_from_jwt(token).key,
            algorithms=["RS256"],
            issuer=issuer,
            audience=audience,
            options={"require": ["exp", "iat", "sub", tenant_claim]},
        )
        roles = claims.get("roles", [])
        if not isinstance(roles, list):
            return None
        return Principal(claims[tenant_claim], claims["sub"], frozenset(roles))

    return authenticate
