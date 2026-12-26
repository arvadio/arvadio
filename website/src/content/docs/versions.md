---
title: Versions and migration
description: Compare Arvadio releases through 0.11.1 and migrate sharing and persistence.
---
| Channel | Installation | Behavior |
| --- | --- | --- |
| [0.8.0 on PyPI](https://pypi.org/project/arvadio/0.8.0/) | `pip install arvadio==0.8.0` or `uv add arvadio==0.8.0` | Sharing enabled by default. Pass `--no-share`. [Archived 0.8 guides](/releases/0.8.0.txt) |
| [0.9.0 on PyPI](https://pypi.org/project/arvadio/0.9.0/) | `pip install arvadio==0.9.0` or `uv add arvadio==0.9.0` | Private by default, strict ASGI profile, SQLite run ledger and replay. Add `arvadio[agents,sqlite,oidc]` for the company example. |
| [0.10.0 on PyPI](https://pypi.org/project/arvadio/0.10.0/) | `pip install arvadio==0.10.0` or `uv add arvadio==0.10.0` | [Interactive tools](/first-graph/#interactive-tools), adapters and PostgreSQL workers. |
| [0.10.1 on PyPI](https://pypi.org/project/arvadio/0.10.1/) | `pip install arvadio==0.10.1` or `uv add arvadio==0.10.1` | Set the UI mode once, export guides offline and keep registered links during DNS delays. |
| [0.11.0 on PyPI](https://pypi.org/project/arvadio/0.11.0/) | `pip install arvadio==0.11.0` | Full mode now offers [custom HTML apps](/interactive/#custom-apps). Use components mode or deny ui:custom_app to exclude generated scripts. |
| [0.11.1 on PyPI](https://pypi.org/project/arvadio/0.11.1/) | `pip install arvadio==0.11.1` | Local native streaming, display validation, custom components and explicit retry controls. |

Use a separate virtual environment for each version. Record the output of `git rev-parse HEAD` for source builds. Check `arvadio --version` before adopting a new API.

```python title="app.py"
import arvadio
arvadio.serve(lambda text: f"Running {arvadio.__version__}", share=False)
```

Run `arvadio run app.py --no-share` and send a message. The version must match the command line. Both lines support Python 3.11–3.14. Node 24 is only needed for frontend development.

## Move a project to 0.9

Back up all stores before switching. Explicitly request `--share` for development links. Existing SQLite metadata gains a schema marker and tables for execution, idempotency and stream frames when opened. Use local disk with WAL support. Older conversations have no historical event journal. Start with fresh storage when adopting a new identity namespace. Migrate ownership only through a reviewed offline mapping.

Test a suspended approval before switching graph versions. Version mismatches block new submissions in the authenticated profile. Roll back to the previous image and matching snapshot if the staging test fails. See [compatibility](https://github.com/arvadio/arvadio/blob/main/COMPATIBILITY.md), [release notes](https://github.com/arvadio/arvadio/blob/main/CHANGELOG.md) and [support](https://github.com/arvadio/arvadio/blob/main/SUPPORT.md).

## Three examples to try

1. Run arvadio --version before copying a new example.
2. If a 0.9 install rejects generative_ui, upgrade and restart before changing your graph.
3. On 0.10.1 replace the explicit invocation helper with a wrapped model and verify both text and chart prompts.

<span id="development-branch-migration"></span>

## Upgrade to 0.11.1

Install with `python -m pip install --upgrade arvadio==0.11.1` or `uv add arvadio==0.11.1`. Restart the server and confirm `arvadio --version` prints 0.11.1. Review [Python signatures](/releases/0.11.1/signatures.md) and [OpenAPI](/releases/0.11.1/openapi.json).

1. Compare your agent's native response against Arvadio using the same saved conversation. A new chat starts a different thread. Keep your existing instructions in your agent. The 0.11.1 wrapper no longer inserts system messages or modifies the developer's instructions.
2. If you use display tools, review [the recommendation for your configured catalog](/cli/#review-display-instructions). A compiled graph retains its own model calls. Use the [node integration](/first-graph/#interactive-tools) if the agent should receive UI tools.
3. Decide whether to allow another provider call after a rejected display. Review [the recovery rules](/interactive/#recovery-and-migration) before enabling `retry_without_ui`.
4. For a custom SSE client, preserve the complete Last-Event-ID string, support replacement snapshots and reconcile the transcript at completion. [Inspect the wire protocol](/runtime/#4-how-sse-reaches-react).
5. Test ordinary chat, a display request, a failed tool call and cancellation on an isolated copy of your application's state before changing the version used by a shared server.
