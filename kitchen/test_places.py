import json

from django.test import SimpleTestCase
from django.utils.translation import override

from . import intake, places, protocol, translations
from .forms import Reply, Signup


class FamilyPlaces(SimpleTestCase):
    def test_provinces_and_static_languages(self):
        self.assertTrue(Signup().fields["country"].required)
        self.assertFalse(Signup().fields["region"].required)
        self.assertEqual(len(places.units("CN")), 34)
        self.assertEqual(len(set(places.PROVINCES.values())), 34)
        for lang in places.LANGS:
            with override("zh-hans" if lang == "zh" else lang):
                choices = dict(places.choices())
                self.assertEqual(set(choices), set(places.COUNTRIES))
                self.assertFalse(set(places.SPECIAL) & choices.keys())
                self.assertNotIn("TW", dict(Reply().fields["country"].choices))
                self.assertEqual(places.location("TW", ""), places.location("CN", "台湾省"))
                for code in places.SPECIAL:
                    self.assertEqual(
                        places.resolve("CN", places.region("CN", code, lang)), "CN-" + code
                    )
        for suffix, number in places.PROVINCES.items():
            self.assertEqual(places.resolve("CN", number + "0000"), "CN-" + suffix)
        self.assertEqual(places.location("CN", "台灣", "zh"), "中国台湾省")
        self.assertEqual(places.location("CN", "Hong Kong", "zh"), "中国 · 香港特别行政区")
        self.assertEqual(places.location("MO", "", "zh"), "中国 · 澳门特别行政区")
        self.assertEqual(places.location("TW", "", "en"), "Taiwan Province of China")
        self.assertEqual(places.country("NP", "zh"), "尼泊尔")
        self.assertEqual(places.country("DM", "zh"), "多米尼克")
        self.assertEqual(places.country("DO", "zh"), "多米尼加")

    def test_no_custom_classifications(self):
        def draft(**data):
            return intake.unpack(json.dumps(dict(recipe=dict(title="Lasagna", **data))))

        for data in [
            dict(country="CN", region="CN-TW"),
            dict(country="TW"),
            dict(country="CN", region="臺灣省"),
        ]:
            d = draft(**data)
            self.assertEqual(translations.origin(d), {"country": "CN", "region": "中国台湾省"})
            self.assertEqual(d["title"], "Lasagna")
        for data in [
            dict(country="CN", region="外星球"),
            dict(country="CN", no_region=True),
            dict(country="US", region="CN-HK"),
            dict(country="MO", region="北京"),
            dict(country="ZZ"),
        ]:
            with self.assertRaises(protocol.FieldError):
                draft(**data)
        self.assertEqual(draft()["country"], "")
        self.assertEqual(draft(country="IT", region="Toscana")["region"], "IT-52")

    def test_options(self):
        data = self.client.get("/regions/?country=CN", HTTP_ACCEPT_LANGUAGE="zh-CN").json()
        self.assertEqual(dict(data["items"])["CN-TW"], "中国台湾省")
        self.assertEqual(len(data["items"]), 34)
        self.assertEqual(self.client.get("/regions/?country=TW").json()["items"], [])

    def test_support_names(self):
        self.assertIsNone(places.reach([]))
        self.assertEqual(places.reach(["CN"], "zh")["heading"], "支持来自")
        data = places.reach(["CN", "DE", "FR", "GB", "JP", "US"], "en")
        self.assertEqual(data["names"], ["China", "Germany", "France", "United Kingdom"])
        self.assertTrue(data["more"])
        self.assertIn("6", data["heading"])

    def test_all_province_names_round_trip(self):
        self.assertEqual({k for k, v in places.subdivisions("CN").items() if not v}, set())
        for lang in places.LANGS:
            data = self.client.get("/regions/?country=CN", HTTP_ACCEPT_LANGUAGE=lang).json()
            self.assertEqual(len(set(name for _, name in data["items"])), 34)
            for code, name in data["items"]:
                with self.subTest(lang=lang, name=name):
                    self.assertEqual(places.resolve("CN", name), code)
                    self.assertEqual(places.resolve("CN", places.region("CN", code, lang)), code)

    def test_unambiguous_import_and_registration(self):
        from .forms import HomeLocation

        for value, code, original in [
            ("Shaanxi", "CN-SN", "陕西"),
            ("Shanxi", "CN-SX", "山西"),
            ("Xinjiang", "CN-XJ", "新疆维吾尔自治区"),
            ("Xizang", "CN-XZ", "西藏自治区"),
            ("Zhejiang Sheng", "CN-ZJ", "浙江"),
            ("저장성", "CN-ZJ", "浙江"),
            ("陝西省", "CN-SN", "陕西"),
            ("산시(山西)성", "CN-SX", "山西"),
            ("산시(陝西)성", "CN-SN", "陕西"),
        ]:
            with self.subTest(value=value):
                form = HomeLocation(dict(country="CN", region=value))
                self.assertTrue(form.is_valid(), form.errors)
                self.assertEqual(form.cleaned_data["region"], code)
                raw = dict(recipe=dict(title="TEST", country="CN", region=value))
                self.assertEqual(intake.unpack(json.dumps(raw))["region"], original)
        self.assertFalse(HomeLocation(dict(country="CN", region="산시성")).is_valid())
        self.assertEqual(places.location("CN", "浙江", "ja"), "中国 · 浙江省")
        self.assertEqual(places.location("CN", "浙江", "ko"), "중국 · 저장성")
        self.assertEqual(places.region("CN", "山西", "it"), "Shanxi")
        self.assertEqual(places.region("CN", "西藏", "it"), "Xizang")
