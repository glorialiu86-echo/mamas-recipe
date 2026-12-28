import json

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase, override_settings

from . import community, translations
from .models import Book, Family, Memory, Page, SearchTag
from .tests import publication


class Search(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("private-user")
        cls.family = Family.objects.create(manager=cls.user, name="小满家")
        cls.it = Family.objects.create(
            manager=User.objects.create_user("it"), name="Famiglia Bianchi"
        )
        cls.base = dict(
            title="手工饺子",
            cook="小梅",
            country="CN",
            region="四川省",
            city="成都",
            language="zh",
            festivals=["春节"],
            relation="妈妈",
            ingredients=[dict(name=s, amount="", unit="") for s in ("西红柿", "鸡蛋")],
            pride="NOTSEARCHABLE",
            steps=["私房测试步骤"],
            cues="未知",
            conditions="未知",
            story="",
            no_region=False,
        )
        cls.cn = cls.make(cls.family)
        cls.pasta = cls.make(
            cls.it,
            title="Lasagne al forno",
            cook="Nonna Rosa",
            country="IT",
            region="Toscana",
            festivals=["Natale"],
            relation="",
            language="it",
            ingredients=[
                dict(name="pomodori", amount="", unit=""),
                dict(name="zucchine", amount="", unit=""),
            ],
        )
        cls.mx = cls.make(
            cls.it,
            title="Tamal de maíz",
            country="MX",
            region="Oaxaca",
            language="es",
            festivals=["Día de Muertos"],
            ingredients=[dict(name="maíz", amount="", unit="")],
            cook="María",
            relation="abuela",
        )

    @classmethod
    def make(cls, family, **changes):
        return Page.objects.create(
            book=Book.objects.create(public=True, family=family),
            number=1,
            approved=True,
            doc={**cls.base, **changes},
        )

    def found(self, **kwargs):
        response = self.client.get("/search/", kwargs)
        self.assertEqual(response.status_code, 200)
        return {p.pk for p in response.context["cards"]}

    def test_ingredient_names_cross_languages_without_sending_or_indexing_steps(self):
        from .models import CoverTranslation, CoverUsage

        general = self.make(self.family, ingredients=[dict(name="猪肉")])
        cut = self.make(self.it, ingredients=[dict(name="pork belly"), dict(name="shiitake")])
        other = self.make(self.it, ingredients=[dict(name="五花肉")], steps=["stir in sesame oil"])
        for name in (
            "猪肉",
            "pork",
            "cerdo",
            "maiale",
            "porc",
            "豚肉",
            "porco",
            "Schweinefleisch",
            "돼지고기",
        ):
            self.assertEqual(self.found(ingredient=name), {general.pk, cut.pk, other.pk})
        for name in ("五花肉", "pork belly", "삼겹살"):
            self.assertEqual(self.found(ingredient=name), {cut.pk, other.pk})
        self.assertEqual(self.found(q="五花肉 香菇"), {cut.pk})
        self.assertFalse(self.found(ingredient="芝麻油"))
        self.assertFalse(self.found(q="sesame oil"))
        self.assertFalse(CoverTranslation.objects.exists())
        self.assertFalse(CoverUsage.objects.exists())

    def test_family_locations_are_independent_of_the_dish(self):
        a = self.make(self.family, title="Lasagna", country="TW", region="Taipei")
        b = self.make(self.family, title="Lasagna", country="CN", region="广东")
        self.assertEqual(self.found(country="China", title="Lasagna"), {a.pk, b.pk})
        self.assertEqual(self.found(country="中国", region="台湾省"), {a.pk})
        self.assertEqual(self.found(region="Taiwan"), {a.pk})
        self.assertEqual(self.found(region="广东省", title="Lasagna"), {b.pk})
        self.assertNotIn(a.pk, self.found(country="Italy"))
        self.assertFalse(self.found(country="TW"))
        self.assertContains(
            self.client.get("/search/", {"region": "台湾"}, HTTP_ACCEPT_LANGUAGE="zh-CN"),
            "中国台湾省",
        )
        url = a.get_absolute_url()
        self.assertEqual(
            self.client.get(url + "card/?art=1&lang=zh").json()["content"]["location"], "中国台湾省"
        )
        self.assertEqual(self.client.get(url + "export/").json()["recipe"]["country"], "CN")
        a.refresh_from_db()
        self.assertEqual(a.doc["country"], "TW")

    def test_country_picker_values_remain_one_filter_in_every_language(self):
        from . import places, search

        for lang in places.LANGS:
            for code, name in places.labels(lang).items():
                with self.subTest(lang=lang, name=name):
                    terms = list(search.filter_terms({"country": name}))
                    self.assertEqual(len(terms), 1)
                    self.assertEqual(search.aliases()[terms[0][1]]["country"], {code.lower()})

    def test_known_country_is_never_corrected_to_another_country(self):
        iraq = self.make(self.family, country="IQ", region="", title="Test kitchen")
        for filters in [
            dict(country="Iran"),
            dict(q="Iran"),
            dict(country="Irán", title="test"),
            dict(country="Iran", random="1"),
        ]:
            with self.subTest(filters=filters):
                self.assertFalse(self.found(**filters))
        self.assertEqual(self.found(country="Iraq", title="kithcen"), {iraq.pk})
        self.assertEqual(self.found(country="Itlay"), {self.pasta.pk})

    def test_complete_region_filter_keeps_its_identity_when_other_terms_are_fuzzy(self):
        west = self.make(self.family, country="US", region="US-WV", title="West kitchen")
        self.assertFalse(self.found(region="Virginia"))
        self.assertFalse(self.found(country="USA", region="Virginia", random="1"))
        east = self.make(self.family, country="US", region="US-VA", title="East kitchen")
        self.assertEqual(self.found(country="美国", region="Virginia"), {east.pk})
        self.assertEqual(
            self.found(country="United States", region="Virginia", title="kithcen"), {east.pk}
        )
        self.assertEqual(self.found(country="US", region="West Virginia"), {west.pk})
        self.assertEqual(self.found(country="US", region="Virg"), {west.pk, east.pk})

    def test_combined(self):
        for query in [
            dict(q="春节 饺子 番茄"),
            dict(q="春节番茄鸡蛋"),
            dict(q="mom Szechuan tomato egg"),
            dict(
                q="小满",
                title="饺",
                ingredient="tomato, huevOS",
                festival="lunar new year",
                relation="Mamá",
                region="sichuan",
                country="中国",
                cook="梅",
            ),
            dict(ingredient="西紅柿、雞蛋", relation="お母さん"),
            dict(ingredient="トマト 卵", country="China"),
            dict(q="dumplings", family="满"),
            dict(ingredient="토마토 계란", region="四川"),
            dict(title="dumplngs"),
            dict(ingredient="西红市", country="CN"),
        ]:
            with self.subTest(query=query):
                self.assertEqual(self.found(**query), {self.cn.pk})
        for query in [
            dict(q="lasagna"),
            dict(q="lasanga"),
            dict(title="千层面"),
            dict(q="lasaña nonna"),
            dict(festival="Noel", relation="奶奶", country="意大利", region="Tuscany"),
            dict(family="Bianci", cook="rosa"),
            dict(title="forn", ingredient="tomatto"),
        ]:
            with self.subTest(query=query):
                self.assertEqual(self.found(**query), {self.pasta.pk})
        for query in [
            dict(q="maiz"),
            dict(country="México", ingredient="とうもろこし"),
            dict(cook="maria", festival="亡灵节"),
            dict(q="día de muertos 玉米"),
        ]:
            with self.subTest(query=query):
                self.assertEqual(self.found(**query), {self.mx.pk})
        self.assertEqual(self.found(ingredient="西红市"), {self.cn.pk, self.pasta.pk})
        self.assertEqual(self.found(ingredient="tomato"), {self.cn.pk, self.pasta.pk})
        self.assertEqual(self.found(festival="春节", country="IT"), set())
        self.assertEqual(self.found(ingredient="饺子"), set())
        self.assertEqual(self.found(q="NOTSEARCHABLE"), set())

    def test_translation_visibility_and_latest_revision(self):
        p = self.cn
        Memory.objects.create(book=p.book, kind="story", text="PRIVATEALBUM")
        p.translations = {
            "en": [
                {
                    "手工饺子": "Signature parcels",
                    "西红柿": "heirloom fruit",
                    "妈妈": "whisper",
                }.get(line, "EN " + line)
                for line in translations.lines(p.doc)
            ]
        }
        p.save(update_fields=["translations"])
        self.assertEqual(self.found(title="signature", ingredient="heirloom"), {p.pk})
        self.assertEqual(self.found(ingredient="parcels"), set())
        self.assertEqual(self.found(q="PRIVATEALBUM"), set())
        p.translations = {}
        p.save(update_fields=["translations"])
        self.assertFalse(self.found(q="heirloom"))
        newer = Page.objects.create(
            book=p.book, number=2, doc={**p.doc, "title": "FUTURE", "festivals": []}
        )
        self.assertFalse(self.found(title="future"))
        self.assertEqual(self.found(festival="春节"), {p.pk})
        newer.approved = True
        newer.save(update_fields=["approved"])
        self.assertFalse(self.found(festival="春节"))
        self.assertEqual(self.found(title="future"), {newer.pk})
        community.take_down(newer)
        self.assertEqual(self.found(title="饺子"), {p.pk})
        self.assertFalse(self.found(title="future"))
        Book.objects.filter(pk=p.book_id).update(hidden=True)
        self.assertFalse(self.found(title="饺子"))
        call_command("rebuild_search")
        self.assertFalse(SearchTag.objects.filter(page__book=p.book).exists())

    @override_settings(COVER_QUEUE=True, COVER_RPM=2, COVER_DAILY_FEN=1)
    def test_public_caption_is_searchable_without_a_second_translation(self):
        from unittest.mock import patch

        from . import covers
        from .models import CoverUsage

        p = self.cn
        p.doc["relation"] = "楼下那位大厨"
        p.save()
        twin = self.make(self.it, relation=p.doc["relation"], steps=["another method"])
        other = self.make(self.it, relation="阿姨", pride="另一句")
        reply = dict(title="Ravioles Esmeralda", pride="EXCLUDEDQUOTE", relation="Dad")
        with patch(
            "kitchen.short_provider.translate", return_value=(json.dumps(reply), 100, 20)
        ) as call:
            self.client.get("/cards/translation/", {"ids": p.pk}, HTTP_ACCEPT_LANGUAGE="es")
            self.assertFalse(self.found(title="Esmeralda"))
            self.assertTrue(covers.run_one())
            self.assertEqual(self.found(title="esmeralda"), {p.pk, twin.pk})
            self.assertEqual(self.found(q="esmeralda", ingredient="tomato", family="小满"), {p.pk})
            self.assertEqual(self.found(title="esmerladA"), {p.pk, twin.pk})
            self.assertEqual(self.found(relation="dad"), {p.pk, twin.pk})
            self.assertFalse(self.found(parent="dad", alignment="good"))
            for field, term in (
                ("q", "EXCLUDEDQUOTE"),
                ("ingredient", "Esmeralda"),
                ("cook", "Dad"),
            ):
                self.assertFalse(self.found(**{field: term}))
            self.assertNotIn(other.pk, self.found(title="esmeralda"))
            self.assertFalse(covers.run_one())
            call.assert_called_once()
            self.assertEqual(CoverUsage.objects.count(), 1)
        call_command("rebuild_search")
        self.assertEqual(self.found(title="esmeralda", relation="Dad"), {p.pk, twin.pk})
        p.translations = {
            "es": ["FirmaFamiliar" if s == p.doc["title"] else s for s in translations.lines(p.doc)]
        }
        p.save(update_fields=["translations"])
        self.assertEqual(self.found(title="esmeralda"), {twin.pk})
        self.assertEqual(self.found(title="FirmaFamiliar"), {p.pk})
        self.assertEqual(self.found(relation="dad"), {twin.pk, p.pk})
        # Older translations rejected by the reader cannot displace a visible title.
        p.translations["es"][0] = "UnpublishedAlias 9876"
        p.save(update_fields=["translations"])
        self.assertEqual(self.found(title="esmeralda"), {p.pk, twin.pk})
        self.assertFalse(self.found(title="UnpublishedAlias"))
        p.translations["es"][0] = "FirmaFamiliar"
        p.save(update_fields=["translations"])
        newer = twin.book.pages.create(
            number=2, approved=True, doc={**twin.doc, "steps": ["updated"]}
        )
        self.assertEqual(self.found(title="esmeralda"), {newer.pk})
        newer.doc["country"] = "IT"
        newer.save(update_fields=["doc"])
        self.assertFalse(self.found(title="esmeralda"))
        community.take_down(newer)
        self.assertEqual(self.found(title="esmeralda"), {twin.pk})
        twin.book.public = False
        twin.book.save(update_fields=["public"])
        self.assertFalse(self.found(title="esmeralda"))

    def test_block_and_random(self):
        self.client.force_login(self.user)
        self.family.blocked.add(self.it)
        for i in range(3):
            self.assertEqual(
                self.client.get("/search/", {"random": 1}).url, self.cn.get_absolute_url()
            )
        self.assertFalse(self.found(country="MX"))
        self.client.logout()
        self.assertEqual(
            self.client.get("/search/", {"random": 1, "country": "MX"}).url,
            self.mx.get_absolute_url(),
        )
        self.assertEqual(
            self.client.get("/search/", {"random": 1, "q": "noresults"}).status_code, 200
        )
        query = " ".join(str(i) for i in range(14))
        retry = self.client.get("/search/", {"q": query, "ingredient": "milk"})
        self.assertContains(retry, 'role="alert"', status_code=400)
        self.assertContains(retry, f'value="{query}"', status_code=400)
        self.assertContains(retry, 'class="refine" open', status_code=400)
        self.assertContains(retry, 'value="milk"', status_code=400)
        for q in ['* " : ()', '" OR title:* --', "<script>"]:
            self.assertEqual(self.found(q=q), set())

    def test_import_tags_and_permission(self):
        self.client.force_login(self.user)
        raw = json.dumps(
            {"format": "mama/1", "recipe": {**self.base, "festivals": ["端午节", "中秋节"]}}
        )
        response = self.client.post("/record/", {"import": "", "raw": raw})
        self.assertContains(response, "端午节, 中秋节")
        self.client.post(
            "/record/",
            dict(
                preview=response.context["token"],
                relation="舅舅",
                festivals="端午节、端午节，元宵节",
                pride="家庭测试",
            ),
        )
        new = Page.objects.last()
        self.assertEqual(new.doc["festivals"], ["端午节", "元宵节"])
        self.assertFalse(self.found(festival="端午"))
        self.client.post(new.get_absolute_url() + "action/", publication(self.client, new))
        self.assertEqual(self.found(festival="dragon boat festival", relation="uncle"), {new.pk})
        self.assertFalse(self.found(festival="中秋"))
        self.client.post(new.get_absolute_url() + "action/", dict(action="withdraw"))
        self.assertFalse(self.found(festival="端午"))
        self.assertFalse(SearchTag.objects.filter(page=new).exists())

    def test_similar_provinces_and_localized_posters(self):
        shanxi = self.make(self.family, region="山西")
        self.assertFalse(self.found(country="CN", region="Shaanxi"))
        self.assertFalse(self.found(q="Shaanxi"))
        shaanxi = self.make(self.family, region="陕西")
        xinjiang = self.make(self.family, region="新疆")
        xizang = self.make(self.family, region="西藏")
        zhejiang = self.make(self.family, region="浙江")
        for name, page in [
            ("Shanxi", shanxi),
            ("Shaanxi", shaanxi),
            ("陝西省", shaanxi),
            ("산시(山西)성", shanxi),
            ("산시(陝西)성", shaanxi),
            ("Xinjiang", xinjiang),
            ("Xizang", xizang),
            ("浙江省", zhejiang),
            ("저장성", zhejiang),
        ]:
            with self.subTest(name=name):
                self.assertEqual(self.found(country="CN", region=name), {page.pk})
                self.assertEqual(self.found(q=name), {page.pk})
        for lang, label in [("ja", "中国 · 浙江省"), ("ko", "중국 · 저장성")]:
            url = zhejiang.get_absolute_url()
            self.assertContains(self.client.get(url, HTTP_ACCEPT_LANGUAGE=lang), label)
            art = self.client.get(url + "card/", dict(art="1", lang=lang)).json()
            self.assertEqual(art["content"]["location"], label)

    def test_full_province_filters_after_reindex(self):
        from . import places, search

        # One page per region, identical dish and family, to catch cross-matches.
        ids = {code: self.make(self.family, region=code).pk for code in places.units("CN")}
        call_command("rebuild_search")
        pages = Page.objects.filter(pk__in=ids.values())
        for code, unit in places.units("CN").items():
            for lang in places.LANGS:
                name = places.unit_label(unit, lang)
                terms = [("region", word) for word in search.parts("region", name)]
                with self.subTest(lang=lang, name=name):
                    matches = search.results(pages, terms).values_list("pk", flat=True)
                    self.assertEqual(list(matches), [ids[code]])
