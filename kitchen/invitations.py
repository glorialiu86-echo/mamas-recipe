"""Editorial examples for the empty shelf and spring invitation, never recipe data."""

from django.utils.translation.trans_real import parse_accept_lang_header

# Each line is a complete phrase. Keep dish names together as the viewport narrows.
LINES = {
    "zh-hans": (
        "一万个孩子心里，",
        "有一万种最好吃的{dish}。",
        "你妈妈做的，好吃在哪儿？",
    ),
    "en": (
        "Ten thousand kids.",
        "Ten thousand recipes for {dish}.",
        "What makes your mum’s special?",
    ),
    "es": (
        "Diez mil familias.",
        "Diez mil maneras de preparar {dish}.",
        "¿Qué te encanta de la receta de mamá?",
    ),
    "fr": (
        "Dix mille familles.",
        "Dix mille recettes de {dish}.",
        "Qu’est-ce qui te plaît dans celle de ta maman ?",
    ),
    "it": (
        "Diecimila famiglie.",
        "Diecimila ricette per {dish}.",
        "Cosa ami di quella della tua mamma?",
    ),
    "ja": (
        "一万人の子どもがいれば、",
        "大好きな{dish}も一万通り。",
        "お母さんの味、どこが好き？",
    ),
    "pt": (
        "Dez mil famílias.",
        "Dez mil receitas de {dish}.",
        "O que você adora na receita da sua mãe?",
    ),
    "de": (
        "Zehntausend Familien.",
        "Zehntausend Rezepte für {dish}.",
        "Was liebst du an Mamas Rezept?",
    ),
    "ko": (
        "만 명의 아이들에겐",
        "저마다 가장 맛있는 {dish} 맛이 있어요.",
        "엄마가 해 주신 건 뭐가 좋아요?",
    ),
}

DISHES = {
    "zh-hans": ("红烧肉", "饺子", "番茄炒蛋"),
    "zh-tw": ("卤肉饭", "牛肉面", "葱油饼"),
    "zh-hk": ("蒸水蛋", "豉油鸡", "煲仔饭"),
    "en": ("roast chicken", "chicken soup", "apple pie"),
    "en-us": ("mac and cheese", "meatloaf", "chicken soup"),
    "en-gb": ("Sunday roast", "shepherd’s pie", "apple crumble"),
    "en-in": ("dal", "aloo paratha", "khichdi"),
    "en-au": ("roast lamb", "sausage roll", "meat pie"),
    "en-ph": ("adobo", "sinigang", "pancit"),
    "es": ("arroz con pollo", "lentejas", "sopa de pollo"),
    "es-es": ("tortilla de patatas", "croquetas", "lentejas"),
    "es-mx": ("chilaquiles", "sopa de fideo", "enchiladas"),
    "es-ar": ("milanesas", "empanadas", "guiso de lentejas"),
    "es-co": ("arepas", "sancocho", "arroz con pollo"),
    "es-pe": ("ají de gallina", "lomo saltado", "arroz con pollo"),
    "fr": ("gratin dauphinois", "poulet rôti", "ratatouille"),
    "fr-ca": ("pâté chinois", "tourtière", "soupe aux pois"),
    "it": ("le lasagne", "il ragù", "le polpette"),
    "ja": ("肉じゃが", "卵焼き", "カレー"),
    "pt": ("arroz de frango", "caldo verde", "arroz doce"),
    "pt-br": ("arroz com feijão", "pão de queijo", "bolo de cenoura"),
    "de": ("Kartoffelsalat", "Frikadellen", "Apfelkuchen"),
    "de-at": ("Kaiserschmarrn", "Erdäpfelsalat", "Marillenknödel"),
    "de-ch": ("Rösti", "Älplermagronen", "Zopf"),
    "ko": ("김치찌개", "계란말이", "불고기"),
}


def invitation(language, accepted):
    # Only use a matching language preference. A locale is not a physical location.
    base = language.split("-")[0]
    dishes = DISHES[language]
    for tag, quality in parse_accept_lang_header(accepted):
        parts = tag.split("-")
        if quality and parts[0] == base and len(parts) > 1 and len(parts[-1]) == 2:
            dishes = DISHES.get(f"{base}-{parts[-1]}", dishes)
            break
    lead, phrase, question = LINES[language]
    before, after = phrase.split("{dish}")
    return dict(
        us=language == "en" and dishes == DISHES["en-us"],
        lead=lead,
        before=before,
        after=after,
        question=question,
        dishes=dishes,
    )
