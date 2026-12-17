"""Check provider-facing examples against JSON Schema and backend validation."""

from copy import deepcopy
from json import JSONDecoder

from jsonschema import Draft202012Validator
from langchain_core.messages import AIMessage

from arvadio import Display
from arvadio._ui.capabilities import Registry
from arvadio._ui.model import definitions, select, surface


def verify():
    registry = Registry(
        "components",
        {},
        {},
        None,
        None,
        Display(mode="components", tool_schema="simple"),
    )
    for kind in ("form", "chart", "table"):
        allowed = select(f"Make a {kind}", registry.allowed(), registry)
        fn = definitions(allowed, registry)[0]["function"]
        schema = fn["parameters"]
        Draft202012Validator.check_schema(schema)
        validate = Draft202012Validator(schema)
        args, _ = JSONDecoder().raw_decode(fn["description"].split("example ")[1])
        assert args["type"] == kind
        # The live prompt supplies only the discriminator. Complete it with
        # the same positive fixtures offline so no sample facts reach a model.
        assert args == (
            {"type": "chart", "kind": "bar"} if kind == "chart" else {"type": kind}
        )
        assert not validate.is_valid(args)
        args.update(
            {
                "chart": {
                    "xKey": "day",
                    "yKey": "count",
                    "data": [{"day": "Fri", "count": 4}],
                },
                "table": {"data": [{"item": "pen", "quantity": 4}]},
                "form": {
                    "fields": [{"label": "Field", "type": "input", "required": True}]
                },
            }[kind]
        )
        validate.validate(args)

        def render(payload, allowed=allowed, name=fn["name"]):
            reply = AIMessage(
                content="",
                tool_calls=[{"name": name, "args": payload, "id": "example"}],
            )
            return surface(reply, registry, allowed, "test", 0)["spec"]["type"]

        assert render(args) == kind
        empty = deepcopy(args)
        empty["fields" if kind == "form" else "data"] = []
        missing = deepcopy(args)
        del missing[
            "xKey" if kind == "chart" else "fields" if kind == "form" else "data"
        ]
        for invalid in [empty, missing, {**args, "html": "untrusted"}]:
            assert not validate.is_valid(invalid), invalid
            try:
                render(invalid)
            except ValueError:
                continue
            raise AssertionError(f"Server accepted invalid {kind}")
        print(
            f"{kind} example accepted, three negative cases rejected by both validators"
        )


if __name__ == "__main__":
    verify()
