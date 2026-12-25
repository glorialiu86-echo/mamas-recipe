"""A cook's relationship to the recorder. Never invert the tribute's speech tag."""

from django.utils.translation import get_language

from .locales import LANGUAGES

LANGS = tuple(code[:2] for code, _ in LANGUAGES)
# Keep maternal and paternal roles distinct even when one language uses one word.
ROWS = [
    tuple(row.split("|"))
    for row in """妈妈|Mom|Mamá|Mamma|Maman|お母さん|Mãe|Mama|엄마
爸爸|Dad|Papá|Papà|Papa|お父さん|Pai|Papa|아빠
奶奶|Paternal grandma|Abuela paterna|Nonna paterna|Grand-mère paternelle|父方の祖母|Avó paterna|Oma väterlicherseits|친할머니
外婆|Maternal grandma|Abuela materna|Nonna materna|Grand-mère maternelle|母方の祖母|Avó materna|Oma mütterlicherseits|외할머니
爷爷|Paternal grandpa|Abuelo paterno|Nonno paterno|Grand-père paternel|父方の祖父|Avô paterno|Opa väterlicherseits|친할아버지
外公|Maternal grandpa|Abuelo materno|Nonno materno|Grand-père maternel|母方の祖父|Avô materno|Opa mütterlicherseits|외할아버지
姐姐|Older sister|Hermana mayor|Sorella maggiore|Grande sœur|姉|Irmã mais velha|Ältere Schwester|언니 또는 누나
哥哥|Older brother|Hermano mayor|Fratello maggiore|Grand frère|兄|Irmão mais velho|Älterer Bruder|오빠 또는 형
妹妹|Younger sister|Hermana menor|Sorella minore|Petite sœur|妹|Irmã mais nova|Jüngere Schwester|여동생
弟弟|Younger brother|Hermano menor|Fratello minore|Petit frère|弟|Irmão mais novo|Jüngerer Bruder|남동생
干妈|Godmother|Madrina|Madrina|Marraine|代母|Madrinha|Patentante|대모
干爸|Godfather|Padrino|Padrino|Parrain|代父|Padrinho|Patenonkel|대부
伴侣|Partner|Pareja|Partner|Partenaire|パートナー|Meu amor|Partnerperson|파트너
邻居|Neighbor|Vecino o vecina|Vicino o vicina|Voisin ou voisine|ご近所さん|Vizinho ou vizinha|Nachbar oder Nachbarin|이웃
朋友|Friend|Amigo o amiga|Amico o amica|Ami ou amie|友人|Amigo ou amiga|Freund oder Freundin|친구
老师|Teacher|Profe|Insegnante|Prof|先生|Professor ou professora|Lehrkraft|선생님
照顾我长大的人|Someone who raised me|Quien me crio|Chi mi ha cresciuto|La personne qui m’a élevé·e|育ててくれた人|Quem me criou|Die Person, die mich großgezogen hat|나를 키워 준 분
阿姨|Auntie|Tía|Zia|Tata|おばさん|Tia|Tante|이모
舅舅|Maternal uncle|Tío materno|Zio materno|Oncle maternel|母方のおじ|Tio materno|Onkel mütterlicherseits|외삼촌
叔叔|Uncle|Tío|Zio|Oncle|おじさん|Tio|Onkel|삼촌
祖辈（奶奶或外婆）|Grandma|Abuela|Nonna|Mamie|おばあちゃん|Avó|Oma|할머니
祖辈（爷爷或外公）|Grandpa|Abuelo|Nonno|Papi|おじいちゃん|Avô|Opa|할아버지""".splitlines()
]
LOOKUP = {label.casefold(): row for row in ROWS for label in row}
for alias, base in {
    "mother": "妈妈",
    "mum": "妈妈",
    "母亲": "妈妈",
    "媽媽": "妈妈",
    "father": "爸爸",
    "父亲": "爸爸",
    "姥姥": "外婆",
    "姥爷": "外公",
    "neighbour": "邻居",
    "鄰居": "邻居",
    "grandmother": "Grandma",
    "grandfather": "Grandpa",
}.items():
    LOOKUP[alias] = LOOKUP[base.casefold()]


def language():
    code = (get_language() or "en")[:2]
    return code if code in LANGS else "en"


def label(value, target):
    row = LOOKUP.get((value or "").strip().casefold())
    if not row or target not in LANGS:
        return ""
    if target == "zh" and value in ("姥姥", "姥爷"):
        return value
    return row[LANGS.index(target)]


def options():
    code = language()
    return [row[LANGS.index(code)] for row in ROWS if code != "zh" or not row[0].startswith("祖辈")]


def celebration(doc):
    code = language()
    credit = doc.get("relation") or doc["cook"]
    name = label(credit, code)
    if code == "en" and name:
        name = (
            "your " + name.lower() if name != "Someone who raised me" else "someone who raised you"
        )
    if code == "zh" and name == "照顾我长大的人":
        name = "照顾你长大的人"
    if code == "ko":
        name = name or credit
        korean_object = (
            "을" if 0xAC00 <= ord(name[-1]) <= 0xD7A3 and (ord(name[-1]) - 0xAC00) % 28 else "를"
        )
        name += korean_object
    name = name or credit
    # Each tuple is a line. Keep short phrases together, even on small phones.
    frames = {
        "zh": ("恭喜！", ("你为{}", "创立了"), ("一个全球后援会！",)),
        "en": ("Congratulations!", ("You’ve started", "a global fan club"), ("for {}!",)),
        "es": ("¡Felicidades!", ("¡Has creado", "un club de fans mundial"), ("para {}!",)),
        "fr": ("Bravo !", ("Tu as créé", "un fan-club mondial"), ("pour {} !",)),
        "it": ("Congratulazioni!", ("Hai creato", "un fan club mondiale"), ("per {}!",)),
        "ja": ("おめでとう！", ("{}の",), ("世界ファンクラブが誕生！",)),
        "pt": ("Parabéns!", ("Você criou", "um fã-clube mundial"), ("para {}!",)),
        "de": ("Glückwunsch!", ("Du hast für {}",), ("einen weltweiten Fanclub", "gegründet!")),
        "ko": ("축하해요!", ("{} 위한",), ("글로벌 팬클럽이", "생겼어요!")),
    }
    cheer, first, last = frames[code]
    return dict(
        cheer=cheer,
        lines=[[phrase.format(name) for phrase in line] for line in (first, last)],
        gap="" if code in ("zh", "ja") else " ",
    )
