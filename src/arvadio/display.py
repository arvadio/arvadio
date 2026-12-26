"""App-scoped authoring contracts. The browser receives validated v1 primitives."""

import re
from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from ._ui.schema import KINDS, validate


class Display(BaseModel):
    """Server-side ceilings. A model can never expand the selected catalog."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    mode: Literal["off", "components", "full"] = "off"
    include: list[str] | None = None
    exclude: list[str] = Field(default_factory=list)
    tool_schema: Literal["compact", "typed", "simple"] = "compact"
    drop_table_chart_hints: bool = False
    retry_without_ui: bool = False
    intent: Literal["auto", "always", "explicit"] | Callable[[str], bool] = "auto"
    verify_display: Callable[[dict], bool] | None = None
    repair: Callable[[dict, str], dict] | None = None
    project: Callable[[str, str], str] | None = None
    max_bytes: int = Field(default=32768, ge=256, le=32768)


class Playground(BaseModel):
    """Stable shell options. The server still enforces all access policies."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    sidebar_width: int = Field(default=268, ge=200, le=360)
    chat_width: int = Field(default=760, ge=480, le=1200)
    radius: int = Field(default=26, ge=0, le=32)
    spacing: int = Field(default=15, ge=8, le=32)
    new_chat: str = Field(default="New chat", min_length=1, max_length=48)
    search: str = Field(default="Search chats", min_length=1, max_length=48)
    welcome: str = Field(default="", max_length=256)
    composer_note: str = Field(default="", max_length=180)
    locale: str = Field(default="en", pattern=r"^[a-zA-Z]{2,3}(-[a-zA-Z0-9]{2,8})*$")
    attachments: bool = True
    inspector: Literal["left", "right"] = "right"
    favicon: str | None = Field(
        default=None,
        pattern=r"^(?:\./|/)[a-zA-Z0-9_-][a-zA-Z0-9_/-]*\.(png|svg|webp|ico)$",
    )


@dataclass(frozen=True)
class Component:
    schema: type[BaseModel]
    render: Callable[[Any], dict]
    description: str
    version: int
    example: dict


class ComponentRegistry:
    """Trusted Python renderers must be pure. They receive only validated props."""

    def __init__(self):
        self._entries: dict[str, Component] = {}

    def register(
        self,
        name: str,
        *,
        schema: type[BaseModel],
        render: Callable[[Any], dict],
        description: str,
        example: dict,
        version: int = 1,
    ):
        if (
            not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_.-]{0,47}", name)
            or name in self._entries
            or name in (*KINDS, "custom_app", "motion_app")
            or len(self._entries) >= 32
        ):
            raise ValueError(
                "Use a unique component name (up to 48 characters, 32 registrations)."
            )
        if (
            not isinstance(schema, type)
            or not issubclass(schema, BaseModel)
            or not callable(render)
            or not description.strip()
            or len(description) > 256
            or type(version) is not int
            or version < 1
        ):
            raise ValueError(
                "Supply a Pydantic model, renderer, short description and positive version."
            )
        schema.model_validate(example, strict=True)
        self._entries[name] = Component(
            schema, render, description, version, deepcopy(example)
        )
        return self

    def catalog(self):
        return {
            name: {
                "version": c.version,
                "description": c.description,
                "properties": c.schema.model_json_schema(),
                "example": deepcopy(c.example),
            }
            for name, c in self._entries.items()
        }

    def compose(self, name: str, props: dict, version: int = 1):
        c = self._entries[name]
        if type(version) is not int or version != c.version:
            raise ValueError("Unsupported component version")
        if (
            not isinstance(props, dict)
            or props.keys() - c.schema.model_json_schema()["properties"].keys()
        ):
            raise ValueError("Unknown component property")
        value = c.schema.model_validate(props, strict=True)
        tree = dict(c.render(value))
        tree.setdefault("schema_version", "1.0")
        return tree

    def preview(self, name: str, props: dict, version: int = 1):
        tree, _ = validate(self.compose(name, props, version), set(KINDS), {}, {})
        return tree.model_dump(mode="json", exclude_none=True, exclude_unset=True)

    def message(self, name: str, props: dict, *, text: str, version: int = 1):
        """Return an AIMessage for a graph node without invoking a model."""
        from langchain_core.messages import AIMessage

        spec = self.preview(name, props, version)
        return AIMessage(
            content=text,
            response_metadata={
                "arvadio_component": {"name": name, "version": version},
                "arvadio_ui": [
                    {"name": "render_ui", "args": {"spec": spec}, "id": spec["id"]}
                ],
            },
        )
