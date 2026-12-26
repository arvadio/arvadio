# Arvadio 0.12.0.dev0 · Python signatures

## arvadio.create_app

Build an ASGI app around a compiled graph or runnable.

```python
create_app(
    agent: Any,
    *,
    generative_ui: Union[Literal['off', 'components', 'full'], arvadio.display.Display] = 'off',
    theme: Literal['dark', 'light', 'system'] = 'dark',
    ui_model: Any = None,
    components: dict[str, dict[str, str]] | arvadio.display.ComponentRegistry | None = None,
    assets: dict[str, str] | None = None,
    font: Literal['system', 'inter', 'serif', 'mono'] = 'inter',
    custom_css: str | None = None,
    adapter: Union[collections.abc.Callable[[Any], Any], Literal['crewai', 'autogen', 'pydantic_ai', 'pydantic_ai_stream', 'llama_index', 'llama_index_stream', 'openai_agents_stream', 'openai_agents'], NoneType] = None,
    production: arvadio.policy.Production | None = None,
    brand: str = 'Arvadio',
    logo: str = './logo.png',
    title: str = 'Arvadio',
    playground: arvadio.display.Playground | None = None,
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
    generative_ui: Union[Literal['off', 'components', 'full'], arvadio.display.Display] = 'off',
    theme: Literal['dark', 'light', 'system'] = 'dark',
    ui_model: Any = None,
    components: dict[str, dict[str, str]] | arvadio.display.ComponentRegistry | None = None,
    assets: dict[str, str] | None = None,
    font: Literal['system', 'inter', 'serif', 'mono'] = 'inter',
    custom_css: str | None = None,
    adapter: Union[collections.abc.Callable[[Any], Any], Literal['crewai', 'autogen', 'pydantic_ai', 'pydantic_ai_stream', 'llama_index', 'llama_index_stream', 'openai_agents_stream', 'openai_agents'], NoneType] = None,
    asgi: bool = False,
    production: arvadio.policy.Production | None = None,
    title: str = 'Arvadio',
    host: str | None = None,
    port: int | None = None,
    open_browser: bool | None = None,
    brand: str = 'Arvadio',
    logo: str = './logo.png',
    share: bool | None = None,
    playground: arvadio.display.Playground | None = None,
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

Call one unbound chat model in a graph node. Preserve developer messages exactly.

```python
invoke_ui(
    model,
    messages,
    *,
    mode: Optional[Literal['off', 'components', 'full']] = None,
    config=None,
)
```

## arvadio.Display

Server-side ceilings. A model can never expand the selected catalog.

```python
Display(
    *,
    mode: Literal['off', 'components', 'full'] = 'off',
    include: list[str] | None = None,
    exclude: list[str] = <factory>,
    tool_schema: Literal['compact', 'typed', 'simple'] = 'compact',
    drop_table_chart_hints: bool = False,
    retry_without_ui: bool = False,
    intent: Union[Literal['auto', 'always', 'explicit'], collections.abc.Callable[[str], bool]] = 'auto',
    verify_display: collections.abc.Callable[[dict], bool] | None = None,
    repair: collections.abc.Callable[[dict, str], dict] | None = None,
    project: collections.abc.Callable[[str, str], str] | None = None,
    max_bytes: Annotated[int, Ge(ge=256), Le(le=32768)] = 32768,
)
```

## arvadio.Playground

Stable shell options. The server still enforces all access policies.

```python
Playground(
    *,
    sidebar_width: Annotated[int, Ge(ge=200), Le(le=360)] = 268,
    chat_width: Annotated[int, Ge(ge=480), Le(le=1200)] = 760,
    radius: Annotated[int, Ge(ge=0), Le(le=32)] = 26,
    spacing: Annotated[int, Ge(ge=8), Le(le=32)] = 15,
    new_chat: Annotated[str, MinLen(min_length=1), MaxLen(max_length=48)] = 'New chat',
    search: Annotated[str, MinLen(min_length=1), MaxLen(max_length=48)] = 'Search chats',
    welcome: Annotated[str, MaxLen(max_length=256)] = '',
    composer_note: Annotated[str, MaxLen(max_length=180)] = '',
    locale: Annotated[str, _PydanticGeneralMetadata(pattern='^[a-zA-Z]{2,3}(-[a-zA-Z0-9]{2,8})*$')] = 'en',
    attachments: bool = True,
    inspector: Literal['left', 'right'] = 'right',
    favicon: Annotated[str | None, _PydanticGeneralMetadata(pattern='^(?:\\./|/)[a-zA-Z0-9_-][a-zA-Z0-9_/-]*\\.(png|svg|webp|ico)$')] = None,
)
```

## arvadio.ComponentRegistry

Trusted Python renderers must be pure. They receive only validated props.

```python
ComponentRegistry(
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
