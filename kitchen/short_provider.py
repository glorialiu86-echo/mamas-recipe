"""Only the card translation worker reads the founder's credentials."""

import csv
import http.client
import json
import os
import re
import ssl
import stat

MODEL = "qwen-flash"
PROMPT = """只翻译家庭相册封面的 title 和 pride 到 target 语言。只输出 JSON 对象，键 title、pride，值为译文。不要解释。
pride 忠实保留原话的亲昵、夸张、幽默、粗口、强度和数字，不润色，不加赞美或情节。origin 只表示家庭手艺传承地，不表示发明地、文化归属或正宗程度，不判定行政归属，country 是 ISO 国家代码，region 是省州。source 是原文语言，target 只是读者语言。结合来源地和原话理解同名菜，不要把读者所在地当作菜品来源。不得输出或翻译地名字段。菜名用当地人能理解的称呼，不偷换成目标地区的类似食品，无法确定时保留原名。禁止猜测食材、肉类种类、产地和做法。若有 term，请在两段中严格采用指定术语。"""


def terminology(payload):
    if (
        payload["origin"]["country"] == "CN"
        and payload["target"] == "es"
        and "饺子" in payload["title"]
    ):
        return {"饺子": "jiaozi"}
    return {}


def credentials():
    path = os.environ["MAMA_TRANSLATOR_CSV"]
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), encoding="utf-8-sig") as f:
        mode = os.fstat(f.fileno()).st_mode
        if not stat.S_ISREG(mode) or mode & 0o077:
            raise ValueError
        values = [v.strip() for row in csv.reader(f) for v in row]
    (key,) = [v for v in values if re.fullmatch(r"sk-[\w.-]{20,256}", v, re.ASCII)]
    (host,) = {
        m.group()
        for v in values
        if (m := re.search(r"[a-z0-9-]+\.cn-beijing\.maas\.aliyuncs\.com", v))
    }
    return host, key


def translate(payload):
    if set(payload) - {"source", "target", "origin", "title", "pride", "relation"}:
        raise ValueError
    if "origin" in payload and set(payload["origin"]) != {"country", "region"}:
        raise ValueError
    prompt = PROMPT
    if "relation" in payload:
        role = "relation 是记录者对大厨的自定义称呼。仅翻译这个称呼，保留感情和人名，保留明确的拟亲关系（干妈是 godmother，不是 auntie），不推测血缘、性别或人物背景。"
        if "title" in payload:
            prompt += " 这次 JSON 还必须包含第三个键 relation。" + role
        else:
            prompt = "仅输出 JSON 对象，唯一的键为 relation，值为 target 语言的译文。" + role
    host, key = credentials()
    content = json.dumps(
        {**payload, "term": terminology(payload) if "title" in payload else {}}, ensure_ascii=False
    )
    if len(content.encode()) > 5000:
        raise ValueError
    body = json.dumps(
        dict(
            model=MODEL,
            enable_thinking=False,
            temperature=0,
            max_tokens=640,
            response_format={"type": "json_object"},
            messages=[dict(role="system", content=prompt), dict(role="user", content=content)],
        )
    )
    conn = http.client.HTTPSConnection(host, timeout=10, context=ssl.create_default_context())
    try:
        conn.request(
            "POST",
            "/compatible-mode/v1/chat/completions",
            body,
            {"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        )
        response = conn.getresponse()
        if response.status != 200:
            raise ConnectionError(response.status)
        data = json.loads(response.read(65536))
        raw = data["choices"][0]["message"]["content"]
        if key in raw or host in raw:
            raise ValueError
        return raw, data["usage"]["prompt_tokens"], data["usage"]["completion_tokens"]
    finally:
        conn.close()
