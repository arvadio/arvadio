# Arvadio 0.9.0 · Python signatures

## arvadio.create_app

Build an ASGI app around a compiled graph or runnable.

```python
create_app(
    agent: Any,
    *,
    production: arvadio.policy.Production | None = None,
    brand: str = 'Arvadio',
    logo: str = './logo.png',
    title: str = 'Arvadio',
    db: Any = None,
    history: str = 'auto',
    thread_ids: collections.abc.Callable[[], collections.abc.Iterable[str]] | None = None,
    accent: str = '#af92ff',
    placeholder: str = 'Ask anything',
    suggestions: list[str] | None = None,
    description: str | None = None,
    stream: bool = True,
    stream_nodes: list[str] | None = None,
    threads: bool = True,
    title_model: Any = None,
    agent_names: dict[str, str] | None = None,
    show_tool_details: bool = False,
    redact: collections.abc.Callable[[str], str] | None = None,
    storage: str | os.PathLike | None = None,
    debug: bool = False,
    max_chars: int = 16000,
    max_active: int = 3,
    requests_per_minute: int = 30,
    allow_regenerate: bool = False,
    async_loop: asyncio.events.AbstractEventLoop | None = None,
    max_workers: int = 32,
    file_mapper: collections.abc.Callable[[str, tuple[arvadio.UploadedFile, ...]], typing.Any] | None = None,
    input_mapper: collections.abc.Callable[[str], typing.Any] | None = None,
    output_mapper: collections.abc.Callable[[typing.Any], str] | None = None,
    context: Any = None,
    history_mapper: collections.abc.Callable[[typing.Any], list[tuple[str, str]]] | None = None,
)
```

## arvadio.serve

Run the packaged chat application. See create_app for chat options.

```python
serve(
    agent: Any,
    *,
    host=None,
    port=None,
    open_browser=None,
    share: bool | None = None,
    **options,
)
```

## arvadio.Production

Explicit fail-closed profile for a TLS-terminated ASGI service.

```python
Production(
    authenticate: 'Callable[[Request], Principal | None]',
    authorize: 'Callable[[Principal, str], bool]',
    graph_version: 'str',
    timeout_seconds: 'int' = 300,
    approval_seconds: 'int' = 900,
    tenant_limit: 'int' = 8,
    recursion_limit: 'int' = 25,
    max_tools: 'int' = 16,
    max_model_calls: 'int' = 16,
    max_tokens: 'int' = 32000,
    scan: 'Callable[[Principal, UploadedFile], bool] | None' = None,
    ready: 'Callable[[], bool] | None' = None,
    observe: 'Callable[[dict], None] | None' = None,
    purge: 'Callable[[Principal, str], None] | None' = None,
)
```

## arvadio.Principal

Principal(tenant: 'str', subject: 'str', roles: 'frozenset[str]' = frozenset())

```python
Principal(
    tenant: 'str',
    subject: 'str',
    roles: 'frozenset[str]' = frozenset(),
)
```

## arvadio.UploadedFile

UploadedFile(name: str, content_type: str, data: bytes)

```python
UploadedFile(
    name: str,
    content_type: str,
    data: bytes,
)
```

## arvadio.current_principal

Available inside authenticated requests, workflow nodes and tools.

```python
current_principal(
)
```

## arvadio.oidc_identity

Verify RS256 access tokens using a fixed issuer, audience and JWKS endpoint.

```python
oidc_identity(
    issuer: 'str',
    audience: 'str',
    jwks_url: 'str',
    *,
    tenant_claim: 'str' = 'tenant_id',
)
```
