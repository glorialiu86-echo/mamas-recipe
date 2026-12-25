"""Original kitchen language and optional quantitative references, in one row."""

from .templatetags.words import say as t

KEYS = ("name", "amount", "unit", "original", "basis")
BASES = ("measured", "estimated")


def parse_row(line):
    parts = [v.strip() for v in line.split("|")]
    return {key: value for key, value in zip(KEYS, parts + ["", ""]) if value or key in KEYS[:3]}


def valid(item):
    # A second, quantified reading needs provenance. Never infer measurement.
    basis = item.get("basis")
    if basis:
        return basis in BASES and bool(item["amount"].strip() and item["unit"].strip())
    return not (item.get("original") and (item["amount"] or item["unit"]))


def reference(item):
    return " ".join(item[k] for k in ("amount", "unit") if item.get(k))


def describe(item):
    amount = reference(item)
    if item.get("basis") == "estimated":
        amount = t("约 ", "≈ ") + amount + t("（AI 估算）", " (AI estimate)")
    original = item.get("original")
    if original and original != reference(item):
        amount = f"{amount} · {original}" if amount else original
    return " ".join(filter(None, [item.get("name"), amount]))
