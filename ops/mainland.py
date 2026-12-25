"""Check reviewed field evidence before starting the public service. No network I/O."""

import json
import os
import re
import sys
from datetime import datetime, timezone
from itertools import product
from pathlib import Path

REPORT = Path("/etc/mamas-recipe.release.json")
RUNS = tuple(
    "/".join(row)
    for row in product(("移动", "联通", "电信"), ("iOS", "Android"), ("系统浏览器", "微信"))
)
STEPS = ("DNS", "TLS", "首页", "图片", "注册", "导入", "上传", "分享", "访客回读", "撤回")
REVIEWS = ("运营主体", "备案适用性", "内容治理", "个人信息与跨境", "发布批准")


def template():
    return {
        "host": "",
        "revision": "",
        "routing": "",
        "bucket": "",
        "endpoint": "",
        "reviews": {item: {"approved": False, "reference": ""} for item in REVIEWS},
        "runs": {
            key: {
                "time": "",
                "province": "",
                "device": "",
                "client": "",
                "evidence": "",
                "mainland_cellular_no_proxy": False,
                "steps": dict.fromkeys(STEPS, "待测"),
            }
            for key in RUNS
        },
    }


def filled(value):
    return isinstance(value, str) and value.strip() not in ("", "待测", "待定", "未通过")


def check(report, env):
    def require(ok, message):
        if not ok:
            raise ValueError(message)

    require(isinstance(report, dict), "invalid report")
    require(re.fullmatch("[a-f0-9]{40}", env.get("MAMA_REVISION", "")), "need release commit")
    require(filled(env.get("MAMA_ROUTING")), "need DNS, origin and CDN configuration ID")
    require(filled(env.get("HOSTS")), "need hostname")
    for field, name in (
        ("host", "HOSTS"),
        ("revision", "MAMA_REVISION"),
        ("routing", "MAMA_ROUTING"),
        ("bucket", "PHOTO_BUCKET"),
        ("endpoint", "PHOTO_ENDPOINT"),
    ):
        require(report.get(field) == env.get(name, ""), f"wrong release: {field}")
    reviews = report.get("reviews")
    for item in REVIEWS:
        review = reviews.get(item) if isinstance(reviews, dict) else None
        require(
            isinstance(review, dict)
            and review.get("approved") is True
            and filled(review.get("reference")),
            f"missing review: {item}",
        )
    runs = report.get("runs")
    require(isinstance(runs, dict) and set(runs) == set(RUNS), "incomplete carrier matrix")
    seen = set()
    for key in RUNS:
        row = runs[key]
        require(
            isinstance(row, dict) and row.get("mainland_cellular_no_proxy") is True,
            f"{key}: need direct mainland cellular test",
        )
        for field in ("time", "province", "device", "client", "evidence"):
            require(filled(row.get(field)), f"{key}: missing {field}")
        when = datetime.fromisoformat(row["time"])
        require(when.tzinfo and when <= datetime.now(timezone.utc), f"{key}: check time")
        evidence = row["evidence"].strip()
        require(evidence not in seen, f"{key}: duplicate evidence reference")
        seen.add(evidence)
        steps = row.get("steps")
        for step in STEPS:
            require(isinstance(steps, dict) and steps.get(step) == "通过", f"{key}: {step}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--template"]:
        print(json.dumps(template(), ensure_ascii=False, indent=2))
    elif len(sys.argv) == 1:
        try:
            check(json.loads(REPORT.read_text(encoding="utf-8")), os.environ)
        except (OSError, ValueError) as error:
            sys.exit(f"Public release blocked: {error}")
    else:
        sys.exit("Usage: mainland.py [--template]")
