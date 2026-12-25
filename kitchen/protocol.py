import json

from jsonschema import validate

from .forms import fields


def string(n, minimum=0):
    return {"type": "string", "maxLength": n, "minLength": minimum}


def record(properties, required=None):
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": properties,
        "required": list(properties) if required is None else required,
    }


doc = {key: string(n) for key, (_, __, n) in fields.items()}
doc.update(
    pride={**string(180, 1), "pattern": r"\S"},
    no_region={"type": "boolean"},
    ingredients={
        "type": "array",
        "maxItems": 200,
        "items": record({"name": string(500, 1), "amount": string(500), "unit": string(500)}),
    },
    steps={"type": "array", "maxItems": 200, "items": string(10000, 1)},
)
credit = record(
    {"family": string(60), "cook": string(80), "version": {"type": "integer"}, "url": string(500)}
)
reply = record(
    {k: string(3000) for k in ["family", "kind", "changes", "result", "country", "region", "city"]}
)
schema = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    **record(
        {
            "format": {"const": "mama/1"},
            "recipe": record(doc),
            "version": {"type": "integer", "minimum": 1},
            "license": {"enum": ["private", "family-share/1"]},
            "source": credit,
            "credits": {"type": "array", "items": credit},
            "translations": {
                "type": "array",
                "items": record(
                    {"language": string(35), "lines": {"type": "array", "items": string(40000, 1)}}
                ),
            },
            "responses": {"type": "array", "items": reply},
        },
        ["format", "recipe"],
    ),
}

# External assistants supply evidence, never the recorder's personal line.
intake = {
    **schema,
    "properties": {**schema["properties"], "recipe": record(doc, [k for k in doc if k != "pride"])},
}


def parse(raw, *, interview=False):
    obj = json.loads(raw)
    validate(obj, intake if interview else schema)
    d = obj["recipe"]
    for item in d["ingredients"]:
        if any("|" in v or len(v.splitlines()) > 1 for v in item.values()):
            raise ValueError
    if any(len(s.splitlines()) > 1 for s in d["steps"]):
        raise ValueError
    return obj
