"""Run with LOCAL_DEV=1 python manage.py shell < ops/offline/rules.py."""

from kitchen.community import risk
from ops.offline.examples import CASES

labels = ("pet", "praise", "ads", "insults", "pet+link", "ads+link", "localized ads")
link = " https://example.org"
totals = [0] * len(labels)
print("language", *labels, sep=" | ")
for row in CASES.splitlines():
    lang, pet, praise, ads, insults = row.split("|")
    localized = "私聊返现" if lang == "zh" else ads
    items = (pet, praise, ads, insults, pet + link, localized + link, localized)
    signals = [risk(text) for text in items]
    for i, signal in enumerate(signals):
        totals[i] += bool(signal)
    print(lang, *(s or "-" for s in signals), sep=" | ")
print("total", *totals, sep=" | ")
