# Arvadio 0.11.0 · Python signatures

## arvadio.create_app

Build an ASGI app around a compiled graph or runnable.

```python
create_app(
    agent: Any,
    *,
    generative_ui: Literal['off', 'components', 'full'] = 'off',
    theme: Literal['dark', 'light', 'system'] = 'dark',
    ui_model: Any = None,
    components: dict[str, dict[str, str]] | None = None,
    assets: dict[str, str] | None = None,
    font: Literal['system', 'inter', 'serif', 'mono'] = 'inter',
    custom_css: str | None = None,
    adapter: Union[collections.abc.Callable[[Any], Any], Literal['crewai', 'autogen', 'pydantic_ai', 'pydantic_ai_stream', 'llama_index', 'openai_agents'], NoneType] = None,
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

Serve a function, runnable or graph with the bundled chat client.

generative_ui defaults to off. Use components with a tool-capable chat
model or full for user-run custom apps and motion previews on compatible clients.
ui_model optionally adds a model call for opaque agents. See create_app
for history, storage, workflow and branding options.

```python
serve(
    agent: Any,
    *,
    generative_ui: Literal['off', 'components', 'full'] = 'off',
    theme: Literal['dark', 'light', 'system'] = 'dark',
    ui_model: Any = None,
    components: dict[str, dict[str, str]] | None = None,
    assets: dict[str, str] | None = None,
    font: Literal['system', 'inter', 'serif', 'mono'] = 'inter',
    custom_css: str | None = None,
    adapter: Union[collections.abc.Callable[[Any], Any], Literal['crewai', 'autogen', 'pydantic_ai', 'pydantic_ai_stream', 'llama_index', 'openai_agents'], NoneType] = None,
    asgi: bool = False,
    production: arvadio.policy.Production | None = None,
    title: str = 'Arvadio',
    host: str | None = None,
    port: int | None = None,
    open_browser: bool | None = None,
    share: bool | None = None,
    **options,
)
```

## arvadio.get_tools

Return fresh LangChain function definitions for a model you own.

```python
get_tools(
    mode: Optional[Literal['off', 'components', 'full']] = None,
)
```

## arvadio.ui

Wrap a LangChain model once. Use normal invoke/ainvoke and inherit serve's mode.

```python
ui(
    model,
)
```

## arvadio.invoke_ui

Call one unbound chat model in a graph node. Retry rejected UI only as text.

```python
invoke_ui(
    model,
    messages,
    *,
    mode: Optional[Literal['off', 'components', 'full']] = None,
    config=None,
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
    resolve: 'Callable[[str, str], Principal | None] | None' = None,
    worker_mode: 'str' = 'both',
    lease_seconds: 'int' = 15,
    max_attempts: 'int' = 1,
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
