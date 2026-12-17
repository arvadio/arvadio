"""Generate public reference artifacts from the actual Python package."""

import inspect
import json
from pathlib import Path

import arvadio
from arvadio._ui.schema import KINDS, Action, Event, Spec

dest = Path("website/public")
schema = arvadio.create_app(str).openapi()
(dest / "openapi.json").write_text(json.dumps(schema, indent=2, sort_keys=True) + "\n")
lines = ["# Arvadio " + arvadio.__version__ + " · Python signatures", ""]
for item in (
    arvadio.create_app,
    arvadio.serve,
    arvadio.get_tools,
    arvadio.ui,
    arvadio.invoke_ui,
    arvadio.Display,
    arvadio.Playground,
    arvadio.ComponentRegistry,
    arvadio.Production,
    arvadio.Principal,
    arvadio.UploadedFile,
    arvadio.current_principal,
    arvadio.oidc_identity,
):
    lines.extend(
        [
            f"## arvadio.{item.__name__}",
            "",
            inspect.getdoc(item) or "",
            "",
            "```python",
            f"{item.__name__}(",
        ]
    )
    for arg in inspect.signature(item).parameters.values():
        if arg.kind == arg.KEYWORD_ONLY and not any(
            "*" == v.strip().rstrip(",")
            for v in lines[lines.index(f"{item.__name__}(") :]
        ):
            lines.append("    *,")
        lines.append(f"    {arg},")
    lines.extend([")", "```", ""])
(dest / "signatures.md").write_text("\n".join(lines))

for filename, kind in [("component", Spec), ("state", Event), ("action", Action)]:
    contract = kind.model_json_schema()
    if kind is Spec:
        for node in (contract, contract["$defs"]["Node"]):
            node["properties"]["type"]["enum"] = list(KINDS)
    (dest / f"ui-{filename}-v1.json").write_text(
        json.dumps(contract, indent=2, sort_keys=True) + "\n"
    )
