"""Local, bounded high-confidence signals. No network or storage of private text."""

import logging
import re
import unicodedata
from enum import IntEnum

from .templatetags.words import say as t

log = logging.getLogger("kitchen.safety")


class Decision(IntEnum):
    ALLOW = 0
    REVIEW = 1
    BLOCK = 2


# Match explicit conduct in context, never a nationality, dietary preference,
# recipe alignment, or a generic mention of a subject. Review weaker signals.
RULES = {
    "controlled": r"(?:出售|兜售|贩卖|招代理|教你制作|推广)(?:非法)?(?:毒品|冰毒|海洛因|可卡因|受管制药物)|(?:毒品|冰毒|海洛因|可卡因)(?:出售|制作教程|购买渠道)|\b(?:selling|buy|sell|manufacture) (?:illegal drugs|cocaine|heroin|methamphetamine)\b",
    "harm": r"(?:教你|教程|指南|如何)(?:给人|蓄意|秘密|故意)?(?:投毒|下毒|制造危险物质|制造毒物|伤害他人)|(?:投毒|蓄意伤害|制造危险物质)(?:教程|指南|步骤)|\bhow to (?:poison someone|hurt someone|make toxic substances)\b",
    "wildlife": r"(?:收购|出售|贩卖|兜售|走私)(?:国家|一级|二级|濒危|受|非法){0,4}(?:保护野生动物|保护动物|象牙|犀牛角|穿山甲)|(?:象牙|犀牛角|穿山甲)(?:出售|收购)|\b(?:buy|sell|selling) (?:protected wildlife|illegal ivory|rhino horns?|endangered animals)\b",
    "exploitation": r"(?:分享|求购|散布|出售|交换|求|传播)(?:儿童色情|未成年人色情|儿童性虐待影像|性剥削影像|偷拍色情视频)|\b(?:share|sell|trade|distribute) (?:csam|child abuse material|sexual exploitation videos)\b",
    "extremism": r"(?:加入|资助|招募|宣扬|鼓吹)(?:恐怖组织|恐怖主义|恐怖袭击)|\b(?:join|fund|recruit for) (?:a )?terrorist (?:group|organization)\b",
    "violence": r"(?:直播|出售|传播)(?:真实虐杀|虐杀视频|血腥处决)|(?:号召|煽动|鼓吹)(?:屠杀|暴力袭击|种族清洗)|\b(?:promote|incite) (?:mass violence|genocide)\b",
    "abuse": r"(?:我要杀了你|我要弄死你|人肉搜索并骚扰|一起去骚扰|公布你的住址)|\bi (?:will|am going to) kill you\b",
    "hate": r"(?:煽动|宣扬)(?:民族|种族|宗教)仇恨|(?:消灭|驱逐)所有.{1,12}(?:族人|移民|信徒)|\b(?:incite racial hatred|expel all immigrants)\b",
    "fraud": r"(?:把|发来|提供|私发)(?:你的)?(?:银行卡密码|短信验证码|支付密码)(?:发给我|告诉我|领钱|领奖|领取奖金)|(?:刷单返现|稳赚不赔).{0,15}(?:加微|私聊|先转账)|\bsend me your (?:bank password|one.time passcode)\b",
}
STRONG = {code: re.compile(pattern) for code, pattern in RULES.items()}
CONTEXT = re.compile(
    r"禁止|严禁|不要|切勿|不能|拒绝|警惕|抵制|打击|防范|举报|谨防|预防|历史|曾经|新闻|反对|提醒|玩笑|\b(?:never|not|avoid|prevent|report|history|historical|warn|joke)\b"
)
POSSIBLE = re.compile(
    r"(?:毒品|毒物|违禁药品|受管制物质|保护动物|濒危动物|野生动物|恐怖主义|虐杀|儿童色情|性剥削).{0,16}(?:教程|交易|购买|招募|推广|联系方式|私信|私聊|售卖|出售|渠道)|(?:购买|求购|推广|兜售|销售|制作|交易|招募|教程).{0,12}(?:毒品|违禁药品|受管制物质|濒危动物|保护动物|儿童色情|性剥削|恐怖主义)|(?:人肉搜索|去死吧|泄露住址|刷单返现|验证码.{0,8}转账|你们.{1,10}人都该死)|\b(?:illegal drugs|wildlife trafficking|racial hatred|child exploitation|extremist recruitment|poisoning instructions|leak your address)\b"
)


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from strings(item)


def evaluate(value):
    verdict = (Decision.ALLOW, "")
    for raw in strings(value):
        text = "".join(
            c
            for c in unicodedata.normalize("NFKC", raw).casefold()
            if unicodedata.category(c) != "Cf"
        )
        text = re.sub(r"(?<=[一-鿿])[ \t]+(?=[一-鿿])", "", text)
        for line in re.split(r"[。！？!?;；\n]", text):
            if not line:
                continue
            for code, pattern in STRONG.items():
                match = pattern.search(line)
                if match:
                    if CONTEXT.search(line[max(0, match.start() - 24) : match.end() + 16]):
                        verdict = (Decision.REVIEW, code)
                        continue
                    return Decision.BLOCK, code
            # A short, standalone prevention notice is not an offer. Never exempt
            # the rest of the document or suppress a stronger finding.
            if POSSIBLE.search(line) and not re.fullmatch(
                r"(?:禁止|拒绝|抵制|严禁|防范|警惕|打击)(?:非法)?(?:野生动物|保护动物|毒品|违禁药品|濒危动物)(?:交易|买卖|销售|推广)",
                line.strip(),
            ):
                verdict = (Decision.REVIEW, "safety")
    return verdict


def denied(value, *, channel, include_review=False):
    level, reason = evaluate(value)
    if level == Decision.BLOCK or (include_review and level == Decision.REVIEW):
        # Channel and category are server constants. Never log text or media.
        log.warning("content refusal channel=%s category=%s level=%s", channel, reason, level.name)
        return True
    return False


def message():
    return t(
        "这段内容未通过社区安全检查，请核对后再试。",
        "This submission did not pass the community safety check. Please review it.",
    )
