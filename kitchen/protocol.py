import json

from jsonschema import validate

from . import measures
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
        "items": record(
            {
                "name": string(500, 1),
                "amount": string(500),
                "unit": string(500),
                "original": {**string(500, 1), "pattern": r"\S"},
                "basis": {"enum": list(measures.BASES)},
            },
            list(measures.KEYS[:3]),
        ),
    },
    steps={"type": "array", "maxItems": 200, "items": string(10000, 1)},
)
credit = record(
    {"family": string(60), "cook": string(80), "version": {"type": "integer"}, "url": string(500)}
)
reply = record(
    {k: string(3000) for k in ["family", "kind", "changes", "result", "country", "region", "city"]}
)
# Optional, independently authored response. Ingredient references are one-based
# positions in this exact version, never inferred by ingredient name.
practice_item = record(
    {
        "action": {"enum": ["amount", "swap", "remove", "add"]},
        "ref": {"type": "integer", "minimum": 1, "maximum": 200},
        **{k: string(120) for k in ("name", "amount", "unit")},
        "reason": string(400),
    },
    ["action"],
)
practice_fields = {
    **{k: string(1000) for k in ("source", "substitutions", "effect", "problems")},
    "actual_yield": string(80),
    "items": {"type": "array", "items": practice_item, "maxItems": 30},
}
reply["properties"]["practice"] = record({**practice_fields, "comparable": {"type": "boolean"}}, [])
schema = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    **record(
        {
            "format": {"const": "mama/1"},
            "recipe": record(doc, [k for k in doc if k != "notes"]),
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

# Optional extension. Keep old documents valid without adding blank tags.
doc["festivals"] = {
    "type": "array",
    "items": {**string(50, 1), "pattern": r"^[^,，;；、\r\n]+$"},
    "maxItems": 8,
    "uniqueItems": True,
}
doc["relation"] = string(50, 1)
doc["highlights"] = {
    "type": "array",
    "minItems": 1,
    "maxItems": 3,
    "uniqueItems": True,
    "items": {**string(80, 1), "pattern": r"^[^\r\n]+$"},
}

memory_kinds = ("first", "why", "story", "interview")
memory_schema = {
    "type": "array",
    "maxItems": 20,
    "items": record(
        {"kind": {"enum": list(memory_kinds)}, "text": {**string(80000, 1), "pattern": r"\S"}}
    ),
}
# Allow an unsigned draft, never a public record without a personal line.
schema["properties"]["recipe"]["properties"]["pride"] = string(180)
schema["if"] = {"not": {"properties": {"license": {"const": "private"}}, "required": ["license"]}}
schema["then"] = {"properties": {"recipe": {"properties": {"pride": {"pattern": r"\S"}}}}}

# External assistants supply evidence, never the recorder's personal line.
intake = {
    "$schema": schema["$schema"],
    **record(
        {
            "format": {"const": "mama/1"},
            "recipe": record(
                {**{k: v for k, v in doc.items() if k != "pride"}, "memories": memory_schema}, []
            ),
        },
        ["format", "recipe"],
    ),
}


class FieldError(ValueError):
    def __init__(self, hint):
        self.hint = hint
        super().__init__(hint)


def parse(raw, *, interview=False):
    obj = json.loads(raw)
    validate(obj, intake if interview else schema)
    d = obj["recipe"]
    if sum(len(item["text"]) for item in d.get("memories", [])) > 80000:
        raise FieldError("recipe.memories · maximum 80000 characters total")
    for i, item in enumerate(d.get("ingredients", [])):
        if not measures.valid(item):
            raise FieldError(
                f"recipe.ingredients[{i}] · keep original words in original. For a reference include amount, unit and basis measured or estimated. Otherwise leave amount and unit empty and omit basis"
            )
        if any("|" in v or len((v + " ").splitlines()) > 1 for v in item.values()):
            raise FieldError(f"recipe.ingredients[{i}] · no | or line breaks")
    for i, step in enumerate(d.get("steps", [])):
        if len(step.splitlines()) > 1:
            raise FieldError(f"recipe.steps[{i}] · one action per string, no line breaks")
    if "highlights" in d:
        # Match whole quantities and qualifications, never excerpts of a longer number.
        facts = [*d.get("steps", [])]
        for key in ("cues", "conditions", "yield_text"):
            facts.extend(d.get(key, "").splitlines())
        for item in d.get("ingredients", []):
            if item.get("basis") == "estimated" or item.get("original"):
                continue
            facts.append(" ".join(v for v in (item["name"], item["amount"], item["unit"]) if v))
        allowed = {fact.strip() for fact in facts}
        for i, line in enumerate(d["highlights"]):
            if not line.strip() or line != line.strip() or line not in allowed:
                raise FieldError(
                    f"recipe.highlights[{i}] · copy one complete step, cue, condition, yield line or ingredient (name amount unit), or omit"
                )
    return obj
