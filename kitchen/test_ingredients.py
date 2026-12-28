import json

from django.core.cache import caches
from django.core.management import CommandError, call_command
from django.test import TestCase

from . import ingredients, tests, translations
from .ingredients import Rule
from .models import Book, Confirmation, Page, SearchTag


class IngredientPolicy(TestCase):
    save = tests.Journey.save
    publish = tests.Journey.publish

    def setUp(self):
        tests.Journey.setUp(self)

    def post(self, **extra):
        return self.client.post(
            self.url + "action/", {**tests.publication(self.client, self.p), **extra}
        )

    def test_food_not_title(self):
        for title, food in [
            ("狗狗生日蛋糕", "鸡肉"),
            ("猫咪食品", "鱼"),
            ("猫肉狗肉的故事", "面粉"),
            ("热狗", "热狗肉肠"),
            ("人形姜饼", "姜"),
            ("万圣节仿人体造型蛋糕", "手指饼干"),
            ("hot dog", "hot dog meat"),
            ("宠物零食", "狗狗饼干"),
            ("内脏", "猪肝"),
            ("猫爪", "猫爪棉花糖"),
        ]:
            with self.subTest(title=title):
                # Independent recipes, each with a separately moderated cover.
                caches["default"].delete(f"publish:{self.home.pk}")
                self.save(
                    title=title, ingredients=food, story="猫狗在厨房里。", conditions="给狗狗吃"
                )
                self.publish()

    def test_restricted(self):
        for name in [
            "鲜狗肉",
            "犬肉",
            "貓肉",
            "猫 肉",
            "Dog meat",
            "carne de gato",
            "viande de chien",
            "개고기",
            "狗肉干",
            "猫肉馅",
        ]:
            self.assertEqual(ingredients.name_rule(name), Rule.PRIVATE, name)
        self.save(ingredients="狗肉", relation="爸爸")
        self.post()
        self.assertContains(
            self.client.get(self.url, HTTP_ACCEPT_LANGUAGE="zh-CN"),
            "Mama’s Recipe 不支持公开发布使用猫肉或狗肉作为食材的食谱。你可以选择保留为私人记录。",
        )
        self.assertFalse(Book.objects.get().public)
        self.assertFalse(SearchTag.objects.exists())
        for path in [
            self.url,
            self.url + "export/",
            self.p.book.get_absolute_url(),
            self.home.get_absolute_url(),
        ]:
            self.assertEqual(self.anon.get(path).status_code, 404)
        for path in ["/", "/search/?ingredient=狗肉", "/search/?parent=dad&alignment=good"]:
            self.assertFalse(self.anon.get(path).context["cards"])

    def test_no_human_drafts(self):
        for name in ["人体组织", "人肉", "人类器官", "human flesh", "human tissue", "人体肝脏"]:
            self.client.post("/record/", {**self.form, "ingredients": name})
            for client, path in [(self.client, "/record/"), (self.client, "/start/")]:
                res = client.post(
                    path, {"import": "", "raw": json.dumps(dict(recipe=dict(ingredients=[name])))}
                )
                self.assertContains(res, "Recipes using human tissue cannot be saved")
            self.assertFalse(Page.objects.exists(), name)
        self.client.post("/record/", {**self.form, "steps": "加入人体组织"})
        self.assertFalse(Page.objects.exists())

    def test_ambiguity(self):
        self.save(ingredients="地羊")
        self.assertContains(self.client.get(self.url), 'id="ingredient-hint"')
        self.post()
        self.assertTrue(Book.objects.get().public)
        self.assertFalse(Confirmation.objects.filter(purpose="ingredients").exists())

    def test_import_revision_held(self):
        self.save()
        self.publish()
        original = self.p
        path = f"/r/{original.book_id}/edit/"
        raw = json.dumps(
            dict(
                recipe=dict(
                    title="TEST revision",
                    language="zh",
                    country="CN",
                    region="浙江",
                    cook="TEST",
                    ingredients=["猫肉"],
                    steps=["煮熟。"],
                )
            )
        )
        preview = self.client.post(path, {"import": "", "raw": raw})
        self.client.post(
            path, {"preview": preview.context["token"], "pride": "TEST", "relation": "妈妈"}
        )
        self.p = Page.objects.last()
        self.assertEqual(self.p.number, 2)
        self.url = self.p.get_absolute_url()
        self.post()
        self.assertEqual(self.anon.get(self.url).status_code, 404)
        self.assertEqual(self.anon.get(original.get_absolute_url()).status_code, 200)
        self.assertNotContains(self.anon.get("/"), "TEST revision")
        self.assertFalse(SearchTag.objects.filter(page=self.p).exists())

    def test_translation(self):
        self.save(ingredients="肉")
        self.publish()
        lines = translations.lines(self.p.doc)
        lines[lines.index("肉")] = "dog meat"
        self.client.post(self.url + "languages/", dict(bundle=json.dumps({"en": lines})))
        self.p.refresh_from_db()
        self.assertEqual(self.p.translations, {"en": translations.lines(self.p.doc)})

    def test_preferences(self):
        self.save(ingredients="fresh cilantro", title="TEST one")
        self.publish()
        first = self.p
        self.save(ingredients="番茄", title="香菜牛肉")
        self.publish()
        path = "/mine/preferences/"

        def home(who, query=""):
            return {p.pk for p in who.get("/" + query).context["cards"]}

        self.assertEqual(home(self.guest), {first.pk, self.p.pk})
        self.guest.post(path, {"ingredients": "芫荽，牛肉"})
        self.assertEqual(home(self.guest), {self.p.pk})
        self.assertEqual(home(self.client), {first.pk, self.p.pk})
        self.assertEqual(home(self.anon), {first.pk, self.p.pk})
        self.assertNotContains(self.guest.get(self.home.get_absolute_url()), 'id="preferences"')
        self.assertEqual(self.guest.get(first.get_absolute_url()).status_code, 200)
        self.assertEqual(
            self.guest.get("/search/?ingredient=香菜").context["cards"].paginator.count, 1
        )
        token = "a" * 32
        caches["discovery"].set(token, [first.book_id, self.p.book_id], 10)
        self.assertEqual(home(self.guest, "?draw=" + token), {self.p.pk})
        self.guest.post(path, {"ingredients": "tomato"})
        self.assertEqual(home(self.guest), {first.pk})
        self.guest.post(path, {"ingredients": ""})
        self.assertEqual(home(self.guest), {first.pk, self.p.pk})

    def test_real_adjustment(self):
        self.save()
        self.publish()
        for food in ["人体组织", "猫肉", "狗肉"]:
            result = self.guest.post(
                self.url + "action/",
                {
                    "action": "note",
                    "kind": "attempt",
                    "result": "TEST",
                    "diff-TOTAL_FORMS": 1,
                    "diff-INITIAL_FORMS": 0,
                    "diff-0-action": "add",
                    "diff-0-name": food,
                },
            )
            self.assertContains(
                result, "human tissue" if food == "人体组织" else "Recreations cannot"
            )
        self.assertFalse(self.p.notes.exists())

    def test_translation_and_broad_preference(self):
        self.save(ingredients="猪肝")
        self.publish()
        first = self.p
        self.save(ingredients="测试食材")
        self.publish()
        lines = translations.lines(self.p.doc)
        lines[lines.index("测试食材")] = "tomatoes"
        self.p.translations = {"en": lines}
        self.p.save(update_fields=["translations"])
        for name, shown in [("offal", self.p), ("pork", self.p), ("番茄", first)]:
            self.guest.post("/mine/preferences/", {"ingredients": name})
            self.assertEqual(list(self.guest.get("/").context["cards"]), [shown])

    def test_steps_and_qualifiers(self):
        for step, rule in [
            ("放入热狗肉肠", Rule.OK),
            ("放入狗肉", Rule.PRIVATE),
            ("不要使用猫肉", Rule.CHECK),
            ("Add dog meat", Rule.PRIVATE),
            ("加入人形姜饼", Rule.OK),
        ]:
            self.assertEqual(ingredients.assess({"steps": [step]}), rule, step)

    def test_preflight_on_legacy_versions(self):
        self.save(ingredients="猫肉")
        call_command("check_ingredients")
        Page.objects.filter(pk=self.p.pk).update(approved=True)
        with self.assertRaises(CommandError):
            call_command("check_ingredients")
        Page.objects.filter(pk=self.p.pk).update(approved=False)
        self.save(ingredients="地羊")
        self.post()
        call_command("check_ingredients")
