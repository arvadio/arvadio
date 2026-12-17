"""Small opt-in model contract. Output always goes through the normal v1 validator."""

from typing import Literal

from pydantic import Field, model_validator

from .schema import Name, Strict, Text, Value


class FieldSpec(Strict):
    label: Text = Field(min_length=1)
    type: Literal["input", "date", "number", "checkbox"] = "input"
    required: bool = False


class Presentation(Strict):
    type: Literal["chart", "table", "form"]
    data: list[dict[Name, Value]] = Field(default_factory=list, max_length=300)
    xKey: Name | None = None
    yKey: Name | None = None
    kind: Literal["bar", "line", "area", "pie", "scatter"] = "bar"
    fields: list[FieldSpec] = Field(default_factory=list, max_length=16)

    @model_validator(mode="after")
    def check(self):
        if self.type == "form":
            if not self.fields or self.model_fields_set - {"type", "fields"}:
                raise ValueError("Provide only type and nonempty fields for a form")
        elif not self.data or not all(self.data) or "fields" in self.model_fields_set:
            raise ValueError("Provide nonempty records and no form fields")
        elif self.type == "table" and self.model_fields_set - {"type", "data"}:
            raise ValueError("Provide only type and data for a table")
        return self

    def spec(self):
        node = {"id": "result", "type": self.type, "schema_version": "1.0"}
        if self.type == "form":
            node["props"] = {"action": "submit"}
            node["children"] = [
                {
                    "id": f"field{i}",
                    "type": field.type,
                    "props": field.model_dump(exclude={"type"}),
                }
                for i, field in enumerate(self.fields)
            ]
        else:
            node["props"] = self.model_dump(
                exclude={"type", "fields"}, exclude_unset=True
            )
        return node


def definition(allowed):
    schema = Presentation.model_json_schema()
    fields = schema.pop("$defs")["FieldSpec"]
    props = schema["properties"]
    kinds = [k for k in ("chart", "table", "form") if k in allowed]
    props["type"]["enum"] = kinds
    if "form" in kinds:
        fields["properties"]["type"]["enum"] = [
            k for k in fields["properties"]["type"]["enum"] if k in allowed
        ]
        if fields["properties"]["type"]["enum"]:
            props["fields"]["items"] = fields
        else:
            kinds.remove("form")
    if not kinds:
        return []
    if "form" not in kinds:
        del props["fields"]
        schema["required"].append("data")
    if "chart" not in kinds:
        for name in ("xKey", "yKey", "kind"):
            del props[name]
    if kinds == ["form"]:
        del props["data"]
        schema["required"].append("fields")
    return [
        {
            "type": "function",
            "function": {
                "name": "render_ui",
                "description": "Use supplied records exactly. Chart needs kind, xKey, numeric yKey and data rows. Table needs data rows. Form needs fields with label, type and required flag. Omit unrelated keys.",
                "parameters": schema,
            },
        }
    ]
