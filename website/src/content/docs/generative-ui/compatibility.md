---
title: "Model compatibility"
description: "Check tool availability, first-pass validity and interaction success separately before choosing a model."
---
Check tool availability, first-pass validity and interaction success separately before choosing a model.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import arvadio

required = {t["function"]["name"] for t in arvadio.get_tools("components")}

def compare(model_tools):
    advertised = set(model_tools.split())
    missing = required - advertised
    if missing:
        return "Missing tools: " + ", ".join(sorted(missing))
    return "Component tool present. Check argument support next."

arvadio.serve(compare, suggestions=["lookup_order", "lookup_order render_ui"])
```

```bash
arvadio run app.py --no-share
```

## Check the result

Paste the tool names from a model request, separated by spaces. With **lookup_order** alone expect **Missing tools: render_ui**. Add **render_ui** and check that the missing-tool warning clears. Next compare [local display definitions](/generative-ui/custom-tools/) with the tool list your provider receives. A successful text turn cannot prove a remote model accepts the schemas.

## How it works

Read the baseline tool definitions before starting the server. During a turn Arvadio restricts the returned tools to the active registry. A text-only run can correctly return an empty catalog.

On two local Qwen3 Q4 runs with 100 cases each, the revised simple contract selected the expected response on 78 and 96 cases for 0.6B and 1.7B respectively. First-pass matching displays succeeded on 32 and 18 of 60 display requests. Neither met the release target. These pre-release measurements used commit 06ee7f8. They do not certify the published wheel.

Each run included 40 ordinary text requests. Neither attempted a display on those requests. A matching schema can still contain invented data. Test filtered rows, chart values and one form submission against known source data.

## If it fails

If tools are rejected before generation, compare supported schema keywords with the provider documentation. If generated values are wrong, check the original records before changing the schema. No hosted provider was certified by this experiment.

## Next steps

[Evaluation record](https://github.com/arvadio/arvadio/blob/main/docs/evidence/parity.md) · [Provider choices](/providers/)
