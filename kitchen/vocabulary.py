"""Small, editable equivalents. Never infer a holiday, origin or recipe fact."""

import re
import unicodedata
from functools import lru_cache

from . import places
from .locales import LANGUAGES
from .relationships import ROWS


def normalize(text):
    # Fold Latin accents without dropping Japanese dakuten or Indic vowels.
    parts = []
    for ch in unicodedata.normalize("NFKC", text).casefold():
        if "LATIN" in unicodedata.name(ch, ""):
            ch = "".join(
                c for c in unicodedata.normalize("NFD", ch) if not unicodedata.combining(c)
            )
        parts.append(ch if ch.isalnum() or unicodedata.category(ch).startswith("M") else " ")
    return " ".join("".join(parts).split())


def groups(table):
    return [
        tuple(dict.fromkeys(normalize(s) for s in line.split("|")))
        for line in table.strip().splitlines()
    ]


FOODS = groups("""
番茄|西红柿|西紅柿|蕃茄|tomato|tomatoes|tomate|tomates|jitomate|pomodoro|pomodori|トマト|토마토|Tomaten
土豆|马铃薯|馬鈴薯|洋芋|potato|potatoes|patata|patate|patatas|pomme de terre|pommes de terre|kartoffel|kartoffeln|じゃがいも|감자|batata|batatas
香菜|芫荽|cilantro|coriander leaves|coriander|coriandolo|coriandre|koriander|fresh coriander|coriandre fraîche|パクチー|고수|coentro
葱花|小葱|青葱|香葱|scallion|scallions|green onion|green onions|spring onion|spring onions|cebollín|cipollotto|小ねぎ|細ねぎ|青ねぎ|쪽파|cebolinha|Frühlingszwiebel|Frühlingszwiebeln|oignon vert|cébette|cebolleta
茄子|eggplant|aubergine|berenjena|melanzana|ナス|가지|berinjela|Auberginen|なす|melanzane
西葫芦|zucchini|courgette|calabacín|ズッキーニ|zucchine|abobrinha|주키니
甜椒|彩椒|bell pepper|capsicum|poivron|pimiento|peperone|パプリカ|Paprika|pimentão|피망|파프리카
辣椒|chili|chilli|chile pepper|peperoncino|唐辛子|고추|guindilla|ají|piment fort|pimenta malagueta|Chilischote
大蒜|蒜头|garlic|ajo|aglio|ail|knoblauch|にんにく|마늘|alho
生姜|薑|姜|ginger|jengibre|zenzero|gingembre|ingwer|しょうが|생강|gengibre
洋葱|洋蔥|onion|onions|cebolla|cipolla|oignon|zwiebel|玉ねぎ|양파|cebola
鸡蛋|雞蛋|egg|eggs|huevo|huevos|uovo|uova|œuf|oeuf|œufs|卵|계란|ovo|oeufs|Ei|Eier|たまご|달걀|ovos
鸡肉|雞肉|chicken|pollo|poulet|hähnchen|鶏肉|닭고기|frango|Huhn|Hühnerfleisch|닭
内脏|內臟|动物内脏|下水|offal|organ meat|organ meats|viscera|casquería|frattaglie|abats|miúdos|innereien|内臓|내장
猪肉|豬肉|pork|cerdo|maiale|porc|schweinefleisch|豚肉|돼지고기|porco
牛肉|beef|carne bovina|carne de res|manzo|bœuf|boeuf|rindfleisch|소고기|쇠고기|carne de vaca
豆腐|tofu|bean curd|두부|とうふ|トウフ
面粉|麵粉|flour|harina|farina|farine|mehl|小麦粉|밀가루|farinha
黄油|黃油|butter|mantequilla|burro|beurre|バター|버터|manteiga
牛奶|milk|leche|latte|lait|milch|牛乳|우유|leite
酱油|醬油|soy sauce|soya sauce|salsa de soja|sauce soja|salsa di soia|醤油|간장|shoyu|Sojasauce|Sojasoße|molho de soja|しょうゆ
苹果|蘋果|apple|apples|manzana|manzanas|mela|mele|pomme|pommes|apfel|りんご|リンゴ|사과|maçã|Äpfel|maçãs
大米|rice|arroz|riso|riz|reis|쌀|稻米|米饭|米飯|ご飯|白米|お米|밥|cooked rice
玉米|玉蜀黍|corn|maize|maíz|mais|とうもろこし|옥수수|milho
花生|落花生|peanut|peanuts|cacahuete|cacahuate|arachide|erdnuss|땅콩|amendoim|amendoins|Erdnüsse|피넛|ピーナッツ
虾|蝦|shrimp|prawn|prawns|camarón|gambero|crevette|海老|えび|새우|shrimps|gamberi|Garnelen|Garnele|camarão|camarones|エビ
三文鱼|鲑鱼|salmon|salmón|salmone|saumon|鮭|연어|lachs|salmão|サーモン|鮭魚
五花肉|猪五花|豬五花|pork belly|panceta de cerdo|pancia di maiale|poitrine de porc|豚バラ|豚ばら|barriga de porco|Schweinebauch|삼겹살
鸡胸肉|雞胸肉|chicken breast|chicken breasts|pechuga de pollo|petto di pollo|blanc de poulet|鶏むね肉|鶏胸肉|peito de frango|Hähnchenbrust|닭가슴살
鸡腿肉|雞腿肉|chicken leg meat|carne de muslo de pollo|polpa di coscia di pollo|chair de cuisse de poulet|鶏もも肉|carne de coxa de frango|Hähnchenkeulenfleisch|닭다리살
生抽|light soy sauce|salsa de soja clara|salsa di soia chiara|sauce soja claire|molho de soja claro|helle Sojasauce|중국식 연간장
老抽|dark soy sauce|salsa de soja oscura|salsa di soia scura|sauce soja foncée|molho de soja escuro|dunkle Sojasauce|노두유
盐|鹽|食塩|salt|sal|sale|sel|Salz|소금
白糖|砂糖|糖|sugar|azúcar|zucchero|sucre|açúcar|Zucker|설탕
黑胡椒|black pepper|pimienta negra|pepe nero|poivre noir|黒こしょう|pimenta do reino|schwarzer Pfeffer|흑후추
芝麻|sesame|sesame seeds|sésamo|ajonjolí|sesamo|sésame|ごま|ゴマ|gergelim|Sesam|참깨
芝麻油|香油|sesame oil|aceite de sésamo|olio di sesamo|huile de sésame|ごま油|óleo de gergelim|Sesamöl|참기름
橄榄油|橄欖油|olive oil|aceite de oliva|olio di oliva|olio d'oliva|huile d'olive|オリーブオイル|azeite|Olivenöl|올리브유
醋|vinegar|vinagre|aceto|vinaigre|酢|Essig|식초
胡萝卜|胡蘿蔔|carrot|carrots|zanahoria|carota|carotte|にんじん|ニンジン|cenoura|Karotte|Möhre|당근
菠菜|spinach|espinacas|spinaci|épinards|ほうれん草|espinafre|Spinat|시금치
黄瓜|黃瓜|青瓜|cucumber|pepino|cetriolo|concombre|きゅうり|キュウリ|Gurke|오이
蘑菇|mushroom|mushrooms|champiñón|champiñones|funghi|champignon|champignons|きのこ|cogumelo|cogumelos|Pilze|버섯
香菇|冬菇|shiitake|shiitakes|しいたけ|椎茸|표고버섯|표고
南瓜|pumpkin|calabaza|zucca|potiron|かぼちゃ|abóbora|Kürbis|호박
红薯|紅薯|地瓜|甘薯|sweet potato|sweet potatoes|batata dulce|boniato|patata dolce|patate douce|さつまいも|batata doce|Süßkartoffel|고구마
柠檬|檸檬|lemon|limón|limone|citron|レモン|limão siciliano|Zitrone|레몬
香蕉|banana|bananas|plátano|banane|バナナ|Bananen|바나나
奶酪|芝士|起司|cheese|queso|formaggio|fromage|チーズ|queijo|Käse|치즈
酸奶|酸乳|yogurt|yoghurt|yogur|yaourt|ヨーグルト|iogurte|Joghurt|요거트
蜂蜜|honey|miel|miele|はちみつ|mel|Honig|꿀
糯米|glutinous rice|sticky rice|arroz glutinoso|riso glutinoso|riz gluant|もち米|Klebreis|찹쌀
面条|麵條|noodles|fideos|nouilles|麺|macarrão|Nudeln|국수
""")

# One-way query expansion. A specific cut must never match a generic name
# simply because a broader query can find both. These keys are lookup terms,
# not assertions added to a family's ingredients.
FOOD_TYPES = {
    "猪肉": ("五花肉", "猪里脊", "豬里脊", "猪肝", "豬肝", "猪蹄", "猪排", "猪肉馅"),
    "牛肉": ("牛腩", "牛排", "牛柳", "牛腱", "牛肝", "牛肚", "牛舌", "牛尾", "牛肉馅"),
    "内脏": (
        "猪肝",
        "豬肝",
        "牛肝",
        "鸡肝",
        "雞肝",
        "猪肚",
        "牛肚",
        "肥肠",
        "肥腸",
        "鸡胗",
        "雞胗",
        "猪心",
        "鸡心",
        "liver",
        "tripe",
        "giblets",
        "gizzard",
    ),
    "鸡肉": ("鸡胸肉", "鸡腿肉"),
    "酱油": ("生抽", "老抽"),
    "蘑菇": ("香菇",),
    "大米": ("糯米",),
}

DISHES = groups("""
饺子|餃子|水饺|水餃|jiaozi|dumplings|dumpling|gyoza|ぎょうざ|만두
千层面|千層麵|lasagna|lasagne|lasaña|ラザニア|라자냐
苹果派|蘋果派|apple pie|tarta de manzana|tarte aux pommes|アップルパイ
红烧肉|紅燒肉|hong shao rou|red braised pork
粽子|糉子|zongzi
月饼|月餅|mooncake|moon cake
玉米粽|tamal|tamales
""")

FESTIVALS = groups("""
春节|春節|过年|新春|农历新年|lunar new year|chinese new year|spring festival|año nuevo lunar|capodanno cinese|nouvel an lunaire|旧正月|설날
除夕|年夜饭|年夜飯|lunar new year's eve|chinese new year's eve
元宵节|元宵節|lantern festival
端午节|端午節|端午|dragon boat festival|duanwu
中秋节|中秋節|中秋|mid autumn festival|mid autumn|moon festival|中秋の名月
圣诞节|聖誕節|圣诞|christmas|xmas|navidad|natale|noël|weihnachten|クリスマス|크리스마스|natal
感恩节|感恩節|thanksgiving|día de acción de gracias|action de grâce
复活节|復活節|easter|pascua|pasqua|pâques|ostern|イースター|páscoa
亡灵节|亡靈節|día de muertos|día de los muertos|day of the dead
开斋节|開齋節|eid al fitr|eid ul fitr|عيد الفطر
排灯节|排燈節|diwali|deepavali|दीवाली
光明节|hanukkah|chanukah|חנוכה
元旦|new year's day|año nuevo|capodanno|お正月
""")

RELATIONS = groups("""
妈妈|媽媽|母亲|母親|老妈|妈咪|mom|mum|mother|mama|mommy|madre|mamá|mamma|maman|mère|mutter|お母さん|母|엄마|어머니|mãe
爸爸|父亲|父親|老爸|爸比|dad|father|papa|daddy|padre|papá|babbo|père|vater|お父さん|父|아빠|아버지|pai
奶奶|祖母|外婆|外祖母|姥姥|阿嬷|阿嫲|grandmother|grandma|granny|nana|nonna|abuela|abuelita|mamie|grand mère|oma|おばあちゃん|할머니|avó
爷爷|爺爺|外公|姥爷|祖父|外祖父|grandfather|grandpa|grandad|nonno|abuelo|papi|grand père|opa|おじいちゃん|할아버지
姐姐|妹妹|姐妹|sister|hermana|sorella|sœur|姉|妹|언니
哥哥|弟弟|兄弟|brother|hermano|fratello|frère|兄|弟|오빠
阿姨|姑姑|姨妈|aunt|auntie|tía|zia|tante
叔叔|舅舅|uncle|tío|zio|oncle
女儿|女兒|daughter|figlia|hija|fille|娘|딸
儿子|兒子|son|figlio|hijo|fils|息子|아들
""")

REGIONS = groups("""
四川|四川省|sichuan|szechuan|szechwan
广东|廣東|广东省|guangdong|kwangtung
陕西|陕西省|shaanxi
山西|山西省|shanxi
山东|山东省|shandong
北京|beijing|peking
上海|shanghai
湖南|湖南省|hunan
福建|福建省|fujian
浙江|浙江省|zhejiang
江苏|江苏省|jiangsu
云南|云南省|yunnan
加利福尼亚|加州|california|californie|カリフォルニア
威斯康星|威斯康辛|wisconsin
纽约|紐約|纽约州|new york|nueva york
德克萨斯|得克萨斯|德州|texas
托斯卡纳|tuscany|toscana|toscane
西西里|sicily|sicilia|sicile
艾米利亚罗马涅|emilia romagna
瓦哈卡|oaxaca
北海道|hokkaido
大阪|osaka
东京|東京|tokyo
""")


@lru_cache(maxsize=1)
def country_names():
    names = {code: {code.lower()} for code in places.COUNTRIES}
    for lang, _ in LANGUAGES:
        for code, label in places.labels(lang[:2]).items():
            names[code].add(normalize(label))
    for code, extra in {
        "CN": "中国|中國|china|prc|中国大陆|mainland china",
        "US": "usa|u s a|united states|美国|美國|美利坚|america",
        "GB": "uk|英国|英國|britain",
        "JP": "日本|japan",
        "IT": "意大利|義大利|italy",
        "MX": "墨西哥|mexico",
        "KR": "韩国|韓國|south korea",
        "DE": "德国|germany",
        "FR": "法国|france",
    }.items():
        names[code].update(extra.split("|"))
    return names


def split_tags(text):
    return list(dict.fromkeys(s.strip() for s in re.split(r"[,，;；、\n]", text) if s.strip()))


# Expand the existing search groups without losing other spellings.
for row in ROWS:
    words = tuple(normalize(v) for v in row)
    for i, group in enumerate(RELATIONS):
        if words[0] in group or words[1] in group:
            RELATIONS[i] = tuple(dict.fromkeys(group + words))
            break
    else:
        RELATIONS.append(words)
ROLE_NAMES = {name for group in RELATIONS for name in group}


def credit_role(name):
    """Only a literal relationship word in the cook credit, never a guessed identity."""
    credit = normalize(name or "")
    if credit in ROLE_NAMES:
        return credit
    first = credit.split(" ", 1)[0]
    if first in ROLE_NAMES and len(first) > 2:
        return first
    return ""
