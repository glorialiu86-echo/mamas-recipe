import json
from copy import deepcopy
from types import SimpleNamespace

from django.conf import settings
from django.test import SimpleTestCase
from jsonschema import ValidationError

from . import intake, interview_v2, protocol


class InterviewV2Tests(SimpleTestCase):
    def test_location_priority(self):
        story = "外婆是湖南人，妈妈现在住在上海。"
        for country, region, city, expected in (
            ("中国", "湖南省", "上海", ("CN", "湖南", "")),
            ("CN", "CN-HN", "上海市", ("CN", "湖南", "")),
            ("China", "Hunan", "Shanghai", ("CN", "湖南", "")),
            ("中国", "湖南", "武汉市", ("CN", "湖南", "")),
            ("中国", "湖南", "长沙", ("CN", "湖南", "长沙")),
            ("中国", "上海", "上海市", ("CN", "上海", "上海市")),
            ("中国", "", "上海", ("CN", "", "上海")),
            ("中国", "湖南", "家乡小镇", ("CN", "湖南", "家乡小镇")),
            ("US", "湖南", "长沙", ("US", "", "")),
            ("US", "California", "San Diego", ("US", "US-CA", "San Diego")),
        ):
            with self.subTest(city=city, region=region):
                doc = intake.unpack(
                    json.dumps(dict(country=country, region=region, city=city, memories=story))
                )
                self.assertEqual((doc["country"], doc["region"], doc["city"]), expected)
                self.assertEqual(doc["memories"][0]["text"], story)

    def test_follow_up_checks_inherited_location(self):
        old = dict(country="CN", region="湖南", city="长沙")
        doc = intake.unpack('{"city":"上海"}', previous=old)
        self.assertEqual(doc["city"], "长沙")
        doc = intake.unpack('{"region":"湖北"}', previous=old)
        self.assertEqual(doc["city"], "")
        self.assertEqual(old["city"], "长沙")

    def test_schema_matches_published_contract(self):
        path = settings.BASE_DIR / "docs" / "interview-v2.schema.json"
        self.assertEqual(interview_v2.SCHEMA, json.loads(path.read_text()))

    def test_fenced_reply_preserves_text(self):
        story = "她说：“抓一把。”\n\n我问：“谁的手？”"
        amount = "一把（这次约 32 克）"
        raw = json.dumps(
            dict(
                country="中国",
                region="江苏",
                city="苏州",
                language="中文",
                ingredients={"name": "500 克装面粉", "amount": amount},
                notes="看锅\n别走开",
                memories=story,
                steps="下锅",
            )
        )
        doc = intake.unpack(f"整理好了\n```json\n{raw}\n```")
        self.assertEqual(
            (doc["country"], doc["region"], doc["city"], doc["language"]),
            ("CN", "江苏", "苏州", "zh"),
        )
        self.assertEqual(doc["notes"], "看锅\n别走开")
        self.assertEqual(doc["steps"], ["下锅"])
        self.assertEqual(
            doc["ingredients"], [dict(name="500 克装面粉", amount="", unit="", original=amount)]
        )
        self.assertEqual(doc["memories"], [dict(kind="story", text=story)])
        self.assertFalse(doc.get("highlights"))
        self.assertFalse(doc.get("pride"))

    def test_any_single_field_and_empty_normalization(self):
        for key in interview_v2.SCHEMA["properties"]:
            with self.subTest(key=key):
                value = {"country": "中国", "region": "湖南", "language": "中文"}.get(key, "口述")
                doc = intake.unpack(json.dumps({key: value}))
                self.assertTrue(doc[key])
        doc = intake.unpack(
            json.dumps(
                dict(
                    ingredients=[
                        {},
                        " ",
                        None,
                        {"name": " "},
                        "500 克装面粉 半袋",
                        {"name": "盐", "amount": None},
                    ],
                    steps=["", None, "搅拌"],
                )
            )
        )
        self.assertEqual(
            doc["ingredients"],
            [
                dict(name="500 克装面粉 半袋", amount="", unit=""),
                dict(name="盐", amount="", unit=""),
            ],
        )
        self.assertEqual(doc["steps"], ["搅拌"])

    def test_optional_details_on_follow_up(self):
        old = {"storage": "冻起来", "festivals": ["冬至"]}
        doc = intake.unpack('{"storage":"","festivals":"，","yield_text":"一大碗"}', previous=old)
        self.assertEqual(doc["storage"], old["storage"])
        self.assertEqual(doc["festivals"], old["festivals"])
        self.assertEqual(doc["yield_text"], "一大碗")
        doc = intake.unpack('{"festivals":"童年，家常菜、童年"}')
        self.assertEqual(doc["festivals"], ["童年", "家常菜"])

    def test_invalid_replies_provide_safe_corrections(self):
        for raw, detail in [
            ('{"title":"SECRET","recipe":{"title":"x"}}', "recipe"),
            ('{"ingredients":[{"name":"SECRET","amount":33}]}', "ingredients[0].amount"),
            ('{"ingredients":{"amount":"SECRET"}}', "name"),
            ('{"ingredients":[{"name":"SECRET","name":"x"}]}', ""),
            ('{"title":"SECRET"} {}', ""),
            ('[{"title":"SECRET"}]', ""),
            ('{"SECRET":"title"}', ""),
            ('{"steps":[null," "],"notes":null,"ingredients":[{}]}', ""),
            ('{"pride":"SECRET","title":"x"}', ""),
        ]:
            with self.subTest(raw=raw):
                with self.assertRaises((protocol.FieldError, ValidationError)) as caught:
                    intake.unpack(raw)
                hint = intake.repair_hint(caught.exception)
                self.assertTrue(hint)
                self.assertIn(detail, hint)
                self.assertNotIn("SECRET", hint)

    def test_repair_hint_for_each_wrong_type_and_empty_document(self):
        with self.assertRaises(protocol.FieldError) as caught:
            intake.unpack("{}")
        self.assertTrue(intake.repair_hint(caught.exception))
        for key in interview_v2.SCHEMA["properties"]:
            with self.subTest(key=key):
                with self.assertRaises(ValidationError) as caught:
                    intake.unpack(json.dumps({key: 123}))
                self.assertIn(key, intake.repair_hint(caught.exception))

    def test_direct_family_fields(self):
        doc = intake.unpack(
            '{"country":"中国","region":"湖南省","language":"中文","memories":"妈妈的做法是我湖南外婆传下来的。"}'
        )
        self.assertEqual((doc["country"], doc["region"], doc["language"]), ("CN", "湖南", "zh"))
        self.assertEqual(doc["memories"][0]["text"], "妈妈的做法是我湖南外婆传下来的。")
        self.assertNotIn("origin", doc)
        doc.update(country="", region="", language="")
        edited = intake.unpack(json.dumps({"recipe": doc}), editing=True)
        self.assertFalse(edited["country"] or edited["language"])
        self.assertEqual(
            intake.unpack('{"country":"France","language":"French"}')["language"], "fr"
        )
        self.assertEqual(
            intake.unpack('{"steps":["锅中水烧开后再放入包好的饺子。"]}')["language"], "zh"
        )

    def test_long_story_survives_editing_without_extra_breaks(self):
        story = "原话" * 3000 + "\n\n最后一段"
        doc = intake.unpack(json.dumps({"memories": story}))
        saved = intake.edited(SimpleNamespace(POST={}), doc)
        self.assertEqual(saved["memories"], [dict(kind="story", text=story)])

    def test_previous_keeps_positions_and_reference_data(self):
        measured = dict(name="小葱", amount="32", unit="克", original="一把", basis="measured")
        estimated = dict(name="面", amount="100", unit="g", basis="estimated")
        old = dict(
            title="面",
            cook="阿芬",
            cues="别等全黑",
            story="SECRET",
            pride="SECRET",
            ingredients=[measured, estimated],
            steps=["烧水", "下面", "搅拌"],
            memories=[dict(kind="story", text="SECRET")],
            festivals=["中秋"],
        )
        snapshot = deepcopy(old)
        raw = json.dumps(
            dict(
                title=" ",
                cook=None,
                steps=["搅拌", "盛盘", "搅拌"],
                ingredients=[
                    dict(name="面", amount="100 g"),
                    dict(name="小葱", amount="一把"),
                    dict(name="小葱", amount="两把"),
                ],
                memories="新故事",
            )
        )
        doc = intake.unpack(raw, previous=old)
        self.assertEqual(old, snapshot)
        for key in ("title", "cook", "cues", "festivals"):
            self.assertEqual(doc[key], old[key])
        self.assertEqual(doc["steps"], [*old["steps"], "盛盘", "搅拌"])
        self.assertEqual(
            doc["ingredients"],
            [measured, estimated, dict(name="小葱", amount="", unit="", original="两把")],
        )
        self.assertNotIn("SECRET", json.dumps(doc))
        self.assertEqual(doc["memories"], [dict(kind="story", text="新故事")])
        self.assertEqual(intake.unpack(raw, previous=doc), doc)

    def test_length_constraint_applies_on_save_and_editor_requires_internal_shape(self):
        title = "面" * 121
        preview = intake.unpack(json.dumps({"title": title}))
        self.assertEqual(preview["title"], title)
        with self.assertRaises(ValidationError):
            intake.edited(SimpleNamespace(POST={}), preview)
        with self.assertRaises(protocol.FieldError):
            intake.unpack('{"title":"x"}', editing=True)
        self.assertEqual(intake.unpack('{"recipe":{"title":"x"}}')["title"], "x")
