"""A version-bound reading of the public recipe, shared by crawlers and home cooks."""

import json

from . import measures, places, practice, translations

FIELDS = """title language cook relation country region city pride festivals highlights
steps notes cues tools conditions yield_text substitutes storage unknown""".split()


def translation_request(facts, target):
    # Personal translation excludes even public attribution, photos and stories.
    fields = """language country region title pride festivals highlights ingredients
    steps notes cues tools conditions yield_text substitutes storage unknown""".split()
    recipe = {k: facts[k] for k in fields if k in facts}
    source = translations.primary(recipe.get("language", ""))
    if source == target:
        request = "First ask which language I need. Then translate this complete family recipe into that language. "
    else:
        origin = f" from {source}" if source else ""
        request = f"Translate this complete family recipe{origin} into {target} (or another language I specify). "
    return (
        request
        + "Return a readable recipe, not JSON. "
        "Country and region describe the family's tradition, not invention or ownership. "
        "Keep them unchanged. Use them to interpret dish names without substituting a local dish. "
        "Retain names with no close equivalent. Quote the original pride verbatim alongside a faithful "
        "translation preserving humor, intensity and exaggeration. Do not rewrite it. "
        "Keep every ingredient and step in order, all quantities, units, conditions and uncertainties. "
        "Translate household measures alongside references. Label estimated values as approximate AI "
        "estimates, distinct from measured values. Never fill gaps, add advice or invent memories.\n"
        + json.dumps(recipe, ensure_ascii=False, separators=(",", ":"))
    )


def public_data(request, page, show_photo, *, allow_notes):
    d = places.projected(page.doc)
    facts = {k: d[k] for k in FIELDS if d.get(k)}
    facts["ingredients"] = [
        {k: item[k] for k in measures.KEYS if item.get(k)} for item in d.get("ingredients", [])
    ]
    url = request.build_absolute_uri(page.get_absolute_url())
    family = page.book.family.name
    facts.update(source=url, version=page.number, family=family, credits=page.credits)
    recipe = {
        "@context": "https://schema.org",
        "@type": "Recipe",
        "@id": url + "#recipe",
        "url": url,
        "version": page.number,
        "creditText": family,
        "recipeIngredient": [
            {
                "@type": "PropertyValue",
                "name": item["name"],
                **({"description": item["original"]} if item.get("original") else {}),
                **({"unitText": item["unit"]} if item.get("unit") else {}),
                **(
                    {"value": ("≈ " if item.get("basis") == "estimated" else "") + item["amount"]}
                    if item.get("amount")
                    else {}
                ),
                **({"propertyID": "mama/1:" + item["basis"]} if item.get("basis") else {}),
            }
            for item in facts["ingredients"]
        ],
        "recipeInstructions": [
            {"@type": "HowToStep", "position": i, "text": step, "url": f"{url}#step-{i}"}
            for i, step in enumerate(d.get("steps", []), 1)
        ],
    }
    for field, key in (
        ("title", "name"),
        ("language", "inLanguage"),
        ("pride", "description"),
        ("yield_text", "recipeYield"),
    ):
        if field in facts:
            recipe[key] = facts[field]
    if d.get("cook"):
        recipe["author"] = {"@type": "Person", "name": d["cook"]}
    if show_photo:
        recipe["image"] = url + "picture/?shared=1"
    if page.credits:
        recipe["isBasedOn"] = [
            {
                "@type": "CreativeWork",
                "url": c["url"],
                "version": c["version"],
                "creditText": c["family"],
                "author": {"@type": "Person", "name": c["cook"]},
            }
            for c in page.credits
        ]
    parts = []
    for key in (
        "notes",
        "cues",
        "tools",
        "conditions",
        "substitutes",
        "storage",
        "unknown",
        "highlights",
        "country",
        "region",
        "city",
        "festivals",
        "relation",
    ):
        if key in facts:
            parts.append({"@type": "CreativeWork", "name": key, "text": facts[key]})
    if parts:
        recipe["hasPart"] = parts
    return dict(
        structured=recipe,
        translation_request=translation_request(facts, page.reader_target),
        teaching_prompt=practice.prompt(page, lesson=facts, allow_notes=allow_notes),
    )
