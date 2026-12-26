"""Small opt-in model contract. Output always goes through the normal v1 validator."""

import re
from typing import Literal

from pydantic import Field, model_validator

from .schema import Name, Strict, Text, Value

REQUESTS = {
    "chart": re.compile(
        r"\b(?:charts?|graphs?|plots?|histograms?|gráfic[oa]s?|grafic[oi]|diagrammes?|(?:balken|linien|kreis|säulen|punkt|flächen)?(?:grafik(?:en)?|diagramme?)|(?:staaf|lijn)?grafiek(?:en)?)\b|चार्ट|图表|グラフ|مخطط",
        re.IGNORECASE,
    ),
    "table": re.compile(
        r"\b(?:tables?|tablas?|tabelas?|tabell[ae]|tabel(?:len)?|tableaux?)\b|तालिका|表格|表に|جدول",
        re.IGNORECASE,
    ),
    "form": re.compile(
        r"\b(?:forms?|formul[aá]rios?|formulaires?|formulare?|formulier(?:en)?|modul[oi] per)\b|फ़?ॉर्म|表单|フォーム|نموذج",
        re.IGNORECASE,
    ),
}


def requested(prompt):
    return {k for k, pattern in REQUESTS.items() if pattern.search(prompt)}


class FieldSpec(Strict):
    label: Text = Field(min_length=1)
    type: Literal["input", "date", "number", "checkbox"]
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
            labels = {field.label.strip().casefold() for field in self.fields}
            if "" in labels or len(labels) != len(self.fields):
                raise ValueError("Use distinct, nonblank field labels")
        elif not self.data or not all(self.data) or "fields" in self.model_fields_set:
            raise ValueError("Provide nonempty records and no form fields")
        elif self.type == "table" and self.model_fields_set - {"type", "data"}:
            raise ValueError("Provide only type and data for a table")
        elif self.type == "table" and any(
            row.keys() != self.data[0].keys() for row in self.data
        ):
            raise ValueError("Use the same column names in every table row")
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
    props["type"]["description"] = (
        "Required component name. Use chart for every chart style. Set the style in kind."
        if "chart" in kinds
        else "Required component name."
    )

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
    if "data" in props:
        props["data"]["description"] = (
            "Flat records with the same column keys in each row. Preserve source values and do not nest records."
        )
        props["data"]["minItems"] = 1
        props["data"]["items"].update(minProperties=1, additionalProperties=False)
    if "fields" in props:
        props["fields"]["minItems"] = 1
    if kinds == ["chart"]:
        schema["required"].extend(["xKey", "yKey"])
        for axis in ["xKey", "yKey"]:
            props[axis] = props[axis]["anyOf"][0]
    # Show discriminators only. Models can mistake sample rows for source data.
    examples = {
        "chart": 'Chart discriminator example {"type":"chart","kind":"bar"}. Add data with all supplied rows. Set xKey and yKey to row keys. Use numeric y values.',
        "table": 'Table discriminator example {"type":"table"}. Add only data with all supplied rows and columns.',
        "form": 'Form discriminator example {"type":"form"}. Use a distinct label for each field. Include type and required. Preserve requested field types and required flags.',
    }
    description = " ".join(examples[k] for k in kinds)
    if len(kinds) == 1:
        kind = kinds[0]
        props["type"]["description"] = f'Required. Always set type to "{kind}".'
        description = (
            f"Render a {kind}. Required arguments: {', '.join(schema['required'])}. "
            + description
        )
    return [
        {
            "type": "function",
            "function": {
                "name": "render_ui",
                "description": description,
                "parameters": schema,
            },
        }
    ]
