"""A version-bound reading of the public recipe, shared by crawlers and home cooks."""

from . import measures, places, practice

FIELDS = """title language cook relation country region city pride festivals highlights
steps cues conditions yield_text substitutes storage unknown""".split()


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
        "cues",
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
        teaching_prompt=practice.prompt(page, lesson=facts, allow_notes=allow_notes),
    )
