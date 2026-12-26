"""Generate public reference artifacts from the actual Python package."""

import ast
import inspect
import json
import re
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

# Keep the local lookup catalog aligned with the development package.

routes = {}
for public in arvadio.__all__:
    value = getattr(arvadio, public)
    routes[public] = {
        "__version__": "versions",
        "tools": "interactive",
        "ui": "interactive",
        "get_tools": "interactive",
        "invoke_ui": "interactive",
        "Display": "interactive",
    }.get(public, "reference")
    if callable(value):
        for name in inspect.signature(value).parameters:
            routes.setdefault(name, "reference")
if "verify_display" in routes:
    routes["verify_display"] = "interactive/#verify-display-data-against-a-trusted-source"
# Resolve documented argument names against the sections that describe them.
# Only existing API entries are eligible, so a prose example cannot add an API.
for line in Path("website/src/content/docs/api-internals.md").read_text().splitlines():
    if line.startswith("## "):
        section = re.sub("[^a-z0-9 ]", "", line[3:].lower()).replace(" ", "-")
    elif line.startswith("| `"):
        for param in re.findall(r"`(\w+)`", line.split("|")[1]):
            if param in routes and routes[param] == "reference":
                routes[param] = "api-internals/#" + section
# Exact option searches should land at the working example. The complete
# signature and grouped implementation details remain in the reference.
for task, names in {
    "streaming": ("stream", "stream_nodes"),
    "threads": ("threads",),
    "persistence": ("storage", "history", "thread_ids", "history_mapper"),
    "chat-history": ("db",),
    "tool-activity": ("show_tool_details", "redact", "agent_names"),
    "uploads": ("file_mapper",),
    "run-controls": ("allow_regenerate",),
    "sharing": ("share", "host"),
    "debugging": ("debug",),
    "generative-ui/models": ("ui_model",),
    "generative-ui/custom-tools": ("get_tools", "tools"),
    "generative-ui/langgraph": ("ui",),
    "interactive": ("generative_ui",),
    "customization/theme": ("theme", "accent", "font"),
    "customization/branding": ("brand", "title", "description", "suggestions"),
    "customization/messages": ("placeholder", "max_chars"),
    "customization/css-localization": ("custom_css",),
}.items():
    for name in names:
        if name in routes:
            routes[name] = task
for kind in KINDS:
    routes.setdefault(kind, "components")
for code in re.findall(
    r"^## ([A-Z]+\d{2})$",
    Path("website/src/content/docs/errors.md").read_text(),
    re.MULTILINE,
):
    routes[code] = "errors/#" + code.lower()
# Extract only literal, developer-facing messages from the sanitized failure
# classifiers. Never copy a live request, untrusted exception or credential.
tree = ast.parse(Path("src/arvadio/feedback.py").read_text())
for func in tree.body:
    if not isinstance(func, ast.FunctionDef) or func.name not in {
        "storage_error",
        "service_hint",
        "_diagnosis",
    }:
        continue
    for statement in ast.walk(func):
        if not isinstance(statement, ast.Return):
            continue
        value = statement.value
        if isinstance(value, ast.Tuple) and len(value.elts) == 2:
            code, value = value.elts
            if (
                isinstance(code, ast.Constant)
                and code.value in routes
                and isinstance(value, ast.Constant)
                and isinstance(value.value, str)
            ):
                routes[value.value] = routes[code.value]
        elif isinstance(value, ast.Constant) and isinstance(value.value, str):
            code = "DB01" if func.name == "storage_error" else "NET01"
            for phrase, target in [
                ("rejected the API key", "MODEL01"),
                ("denied access", "MODEL01"),
                ("usage limit", "MODEL02"),
                ("requested resource", "MODEL03"),
            ]:
                if phrase in value.value:
                    code = target
            routes[value.value] = routes[code]
Path("website/src/catalog.json").write_text(
    json.dumps(routes, indent=2, sort_keys=True) + "\n"
)

# Expose the same verified wording in HTML, Pagefind and the offline guide.
# Replace only generated blocks, leaving the human-written remediation intact.
error_page = Path("website/src/content/docs/errors.md")
content = re.sub(
    r"\n<!-- messages:start -->.*?<!-- messages:end -->\n",
    "",
    error_page.read_text(),
    flags=re.DOTALL,
)
for code in re.findall(r"^## ([A-Z]+\d{2})$", content, re.MULTILINE):
    hints = sorted(
        text
        for text, route in routes.items()
        if route == f"errors/#{code.lower()}" and len(text) > 32
    )
    if not hints:
        continue
    block = (
        "\n<!-- messages:start -->\n**Messages in the development branch**\n\n"
        + "".join(f"- `{text}`\n" for text in hints)
        + "<!-- messages:end -->\n"
    )
    content = content.replace(f"## {code}\n", f"## {code}\n" + block, 1)
error_page.write_text(content)
