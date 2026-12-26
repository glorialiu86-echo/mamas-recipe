"""Rebuild the private, local interview card. Never include it in a field kit."""

from base64 import b64encode
from html import escape
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parents[2]
CARD = ROOT / "data/first-family.html"


def render():
    assets = ROOT / "static"

    def content(name):
        return escape((assets / name).read_text(encoding="utf-8-sig"))

    def image(name):
        return b64encode((assets / name).read_bytes()).decode("ascii")

    template = Path(__file__).with_name("family-card.html").read_text()
    return Template(template).substitute(
        CREW=image("crew.png"),
        LOGO=image("masthead.svg"),
        INTERVIEW=content("interview-zh.txt"),
        EXPORT=content("export-zh.txt"),
    )


if __name__ == "__main__":
    CARD.parent.mkdir(exist_ok=True)
    CARD.write_text(render())
