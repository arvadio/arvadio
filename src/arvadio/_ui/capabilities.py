import re
from contextvars import ContextVar
from dataclasses import dataclass

from pydantic import TypeAdapter

from ..policy import current_principal
from .schema import KINDS, Name, validate, walk

client_types = ContextVar("client_types", default=None)


@dataclass
class Registry:
    mode: str
    aliases: dict
    assets: dict
    policy: object
    model: object
    display: object = None
    custom: object = None
    playground: object = None

    def __post_init__(self):
        if self.mode not in ("off", "components", "full"):
            raise ValueError('Set generative_ui to "off", "components" or "full".')
        if self.display:
            known = set(KINDS) | set(self.aliases) | {"motion_app", "custom_app"}
            if self.custom:
                known.update(self.custom.catalog())
            if (set(self.display.include or []) | set(self.display.exclude)) - known:
                raise ValueError(
                    "Unknown Display.include or exclude name. Use registered or built-in types."
                )
        for key, entry in self.aliases.items():
            TypeAdapter(Name).validate_python(key)
            if (
                key in (*KINDS, "motion_app", "custom_app")
                or not isinstance(entry, dict)
                or entry.get("renderer") not in KINDS
                or not isinstance(entry.get("description"), str)
                or len(entry["description"]) > 120
            ):
                raise ValueError("Set a component description and built-in renderer.")
        for key, path in self.assets.items():
            TypeAdapter(Name).validate_python(key)
            if (
                not isinstance(path, str)
                or not re.fullmatch(
                    r"/[\w/-][\w./-]*\.(png|jpg|webp|pdf|mp3|mp4|wav)", path
                )
                or path.startswith("//")
                or ".." in path
            ):
                raise ValueError("Use a same-origin media path.")
        if self.model is not None and not callable(
            getattr(self.model, "bind_tools", None)
        ):
            raise ValueError("ui_model needs a chat model with bind_tools.")

    def permit(self, operation):
        if not self.policy:
            return True
        try:
            return self.policy.authorize(current_principal(), operation) is True
        except Exception:  # noqa: BLE001 - policy failure disables optional features
            return False

    def allowed(self, isolated=False):
        if self.mode == "off" or not self.permit("ui:render"):
            return ()
        base = [
            k
            for k in KINDS
            if (self.assets or k not in ("image", "audio", "video", "pdf"))
            and self.permit("ui:" + k)
        ]
        if self.mode == "full" and isolated and self.permit("ui:motion_app"):
            base.append("motion_app")
        if self.mode == "full" and isolated and self.permit("ui:custom_app"):
            base.append("custom_app")
        choices = tuple(
            base
            + [
                k
                for k, v in self.aliases.items()
                if v["renderer"] in base and self.permit("ui:" + k)
            ]
        )

        if self.display:
            selected = self.display.include
            choices = tuple(
                k
                for k in choices
                if k not in self.display.exclude and (selected is None or k in selected)
            )
        requested = client_types.get()
        return (
            choices
            if requested is None
            else tuple(k for k in choices if k in requested)
        )

    def catalog(self):
        if not self.custom or self.mode == "off" or not self.permit("ui:render"):
            return {}
        return {
            k: v
            for k, v in self.custom.catalog().items()
            if self.permit("ui:" + k)
            and k not in self.display.exclude
            and (self.display.include is None or k in self.display.include)
        }

    def check_component(self, component):
        """Recheck renderer identity on every read, export, event and edit."""
        if component is None:
            return
        if not isinstance(component, dict) or set(component) != {"name", "version"}:
            raise ValueError("Invalid component identity")
        name = component["name"]
        version = component["version"]
        catalog = self.catalog()
        if (
            not isinstance(name, str)
            or name not in catalog
            or type(version) is not int
            or version != catalog[name]["version"]
        ):
            raise ValueError("Component unavailable or version changed")

    def parse(self, raw, allowed):
        return validate(
            raw,
            set(allowed).intersection(
                self.allowed(bool({"motion_app", "custom_app"}.intersection(allowed)))
            ),
            self.aliases,
            self.assets,
        )

    def public(self, row, isolated=False):
        items = row.pop("surfaces", [])
        if not items or self.mode == "off":
            return
        allowed = self.allowed(isolated)
        row["surfaces"] = []
        for item in items:
            try:
                self.check_component(item.get("component"))
                tree, _ = self.parse(item["spec"], allowed)
                if any(
                    self.aliases.get(n.type, {}).get("renderer", n.type)
                    != item["types"].get(n.id)
                    for n in walk(tree)
                ):
                    continue
            except (ValueError, TypeError, KeyError):
                continue
            row["surfaces"].append(item)
        if len(row["surfaces"]) < len(items):
            row["displayNotice"] = (
                "A saved display is unavailable with this client, component version or permission. Its text is still available."
            )
