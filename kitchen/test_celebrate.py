from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from django.utils.translation import override

from . import relationships, tests
from .models import Book, Family, Page


class FirstPublication(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user("recorder")
        self.family = Family.objects.create(manager=self.user, name="一桌人")
        self.client.force_login(self.user)
        self.p = self.draft()
        self.url = self.p.get_absolute_url()

    def draft(self, relation="妈妈"):
        return Page.objects.create(
            book=Book.objects.create(family=self.family),
            number=1,
            doc=dict(
                title="TEST",
                cook="阿梅",
                relation=relation,
                pride="亲笔",
                language="zh",
                country="CN",
                region="上海",
                no_region=False,
                city="",
                story="",
                ingredients=[dict(name="样本", amount="", unit="")],
                steps=["样本"],
                cues="待问",
                tools="",
                conditions="不清楚",
                yield_text="",
                storage="",
                substitutes="",
                unknown="",
            ),
        )

    def publish(self, page):
        return self.client.post(page.get_absolute_url() + "action/", tests.publication(self.client,page))

    def test_once_per_family(self):
        self.assertFalse(Family.objects.get().has_published)
        held = self.draft()
        held.doc["pride"] = "Contact me: test@example.org"
        held.save()
        self.publish(held)
        self.assertFalse(Family.objects.get().has_published)
        path = self.publish(self.p).url
        self.assertEqual(path, self.url + "celebrate/")
        resp = self.client.get(path, HTTP_ACCEPT_LANGUAGE="zh-CN")
        self.assertContains(resp, "你为妈妈")
        self.assertContains(resp, "一个全球后援会！")
        self.assertContains(resp, "已公开")
        self.assertContains(resp, self.url + "card/#share", count=1)
        self.assertContains(resp, "分享")
        self.assertNotContains(resp, self.url + "thanks/setup/")
        self.assertContains(resp, self.family.get_absolute_url())
        self.assertRedirects(self.client.get(path), self.url, fetch_redirect_response=False)
        self.client.post(self.url + "action/", dict(action="withdraw"))
        self.assertEqual(self.publish(self.p).url, self.url)
        second = self.draft("邻居")
        self.assertEqual(self.publish(second).url, second.get_absolute_url())

    def test_withdraw_before_redirect(self):
        path = self.publish(self.p).url
        self.client.post(self.url + "action/", dict(action="withdraw"))
        self.assertNotContains(self.client.get(path, follow=True), "party-close")

    def test_labels(self):
        for row in relationships.ROWS:
            self.assertEqual(len(row), 9)
            for index, code in enumerate(relationships.LANGS):
                self.assertEqual(relationships.label(row[0], code), row[index])
        for code, name, expected in [
            ("zh-hans", "外婆", "你为外婆创立了一个全球后援会！"),
            ("zh-hans", "邻居", "你为邻居创立了一个全球后援会！"),
            ("en", "妈妈", "You’ve started a global fan club for your mom!"),
            ("en", "邻居", "You’ve started a global fan club for your neighbor!"),
            ("zh-hans", "", "你为阿梅创立了一个全球后援会！"),
        ]:
            with override(code):
                ctx = relationships.celebration(dict(cook="阿梅", relation=name))
                self.assertEqual(
                    ctx["gap"].join(v for line in ctx["lines"] for v in line), expected
                )
