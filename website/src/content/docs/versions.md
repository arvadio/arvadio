---
title: Versions and migration
description: Compare Arvadio releases through 0.11.0 and migrate sharing and persistence.
---
| Channel | Installation | Behavior |
| --- | --- | --- |
| [0.8.0 on PyPI](https://pypi.org/project/arvadio/0.8.0/) | `pip install arvadio==0.8.0` or `uv add arvadio==0.8.0` | Sharing enabled by default. Pass `--no-share`. [Archived 0.8 guides](/releases/0.8.0.txt) |
| [0.9.0 on PyPI](https://pypi.org/project/arvadio/0.9.0/) | `pip install arvadio==0.9.0` or `uv add arvadio==0.9.0` | Private by default, strict ASGI profile, SQLite run ledger and replay. Add `arvadio[agents,sqlite,oidc]` for the company example. |
| [0.10.0 on PyPI](https://pypi.org/project/arvadio/0.10.0/) | `pip install arvadio==0.10.0` or `uv add arvadio==0.10.0` | [Interactive tools](/first-graph/#interactive-tools), adapters and PostgreSQL workers. |
| [0.10.1 on PyPI](https://pypi.org/project/arvadio/0.10.1/) | `pip install -U arvadio` or `uv add --upgrade arvadio` | Set the UI mode once, export guides offline and keep registered links during DNS delays. |
| [0.11.0 on PyPI](https://pypi.org/project/arvadio/0.11.0/) | `pip install -U arvadio` | Full mode now offers [custom HTML apps](/interactive/#custom-apps). Use components mode or deny ui:custom_app to exclude generated scripts. |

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
