---
title: "Export a debug report"
description: "Collect reproducible version information without exporting prompts, keys or checkpoint contents."
---
Collect reproducible version information without exporting prompts, keys or checkpoint contents.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import arvadio
import json
import platform
from importlib.metadata import version, PackageNotFoundError

report = {"python": platform.python_version()}
for name in ("arvadio", "langchain-core", "langgraph", "fastapi"):
    try:
        report[name] = version(name)
    except PackageNotFoundError:
        report[name] = "absent"
def versions(question):
    return json.dumps(report, indent=2)

arvadio.serve(versions, host="127.0.0.1", history="browser")
```

```bash
arvadio run app.py --no-share
```

## Check the result

Send **versions**. Copy the answer into `versions.json`. Open the file and confirm it contains only the expected package names, versions and Python version.

## How it works

Package metadata identifies the environment that actually launches the script. For a development Inspector export, review the copied trace separately. Include the failing step, a synthetic prompt, expected behavior and a minimal graph in your report.

## If it fails

Do not attach raw database files, terminal history, environment variables, share links or unreviewed provider payloads. Replace customer data with a fixture. Report security issues privately.

## Next steps

[Open an issue](https://github.com/arvadio/arvadio/issues/new/choose) · [Security policy](https://github.com/arvadio/arvadio/security/policy)
