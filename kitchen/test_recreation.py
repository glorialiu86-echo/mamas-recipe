from django.test import TestCase

from . import tests
from .models import Note
from .views import milestones


class ReturnToKitchen(TestCase):
    save = tests.Journey.save
    publish = tests.Journey.publish

    def setUp(self):
        tests.Journey.setUp(self)
        self.save()
        self.publish()
        self.action = self.url + "action/"

    def test_only_an_explicit_success_counts(self):
        reply = dict(action="note", result="TEST", consent="on")
        self.assertEqual(self.guest.post(self.action, reply).status_code, 200)
        self.assertFalse(Note.objects.exists())
        for kind in ["issue", "safety", "attempt"]:
            self.guest.post(self.action, dict(reply, kind=kind))
        self.assertEqual(milestones(self.home)["success"], 0)
        self.assertEqual(
            self.client.post(self.action, dict(reply, kind="success")).status_code, 400
        )
        self.guest.post(self.action, dict(reply, kind="success", country="ES", share_origin="on"))
        self.assertEqual(milestones(self.home)["success"], 1)
        self.assertEqual(list(milestones(self.home)["places"]), ["ES"])

    def test_thanks_belong_to_one_visible_letter(self):
        n = Note.objects.create(
            page=self.p, family=self.other.family, result="TEST", kind="attempt"
        )
        path = n.get_absolute_url()
        data = dict(action="thanks", id=n.pk)
        self.assertEqual(self.guest.post(self.action, data).status_code, 404)
        self.assertNotContains(self.anon.get(path), 'class="family-thanks"')
        self.assertRedirects(self.client.post(self.action, data), path)
        n.refresh_from_db()
        when = n.thanked_at
        self.assertIsNotNone(when)
        self.client.post(self.action, data)
        n.refresh_from_db()
        self.assertEqual(n.thanked_at, when)
        self.assertEqual(milestones(self.home)["success"], 0)
        self.assertContains(self.anon.get(path), 'class="family-thanks"')
        self.assertContains(self.guest.get(self.other.family.get_absolute_url()), path)
        self.home.blocked.add(self.other.family)
        self.assertEqual(self.client.post(self.action, data).status_code, 404)
        self.assertRedirects(
            self.client.post(self.action, dict(action="undo-thanks", id=n.pk)), path
        )
        self.assertNotContains(self.anon.get(path), 'class="family-thanks"')
        self.home.blocked.clear()
        n.hidden = True
        n.save()
        self.assertEqual(self.client.post(self.action, data).status_code, 404)
        self.assertNotContains(self.guest.get(self.other.family.get_absolute_url()), path)
        self.assertEqual(self.anon.get(path).status_code, 404)
        n.hidden = False
        n.kind = "issue"
        n.save()
        self.assertEqual(self.client.post(self.action, data).status_code, 404)
        n.kind = "success"
        n.save()
        self.save()
        self.publish()
        self.assertEqual(self.client.post(self.url + "action/", data).status_code, 404)
        self.client.post(self.action, dict(action="withdraw"))
        self.assertEqual(self.client.post(self.action, data).status_code, 404)
        self.assertEqual(self.anon.get(path).status_code, 404)
        self.assertNotContains(self.guest.get(self.other.family.get_absolute_url()), path)

    def test_signup_never_sends_guests_offsite(self):
        self.assertRedirects(self.client.get("/signup/?next=//example.org"), "/")
        self.assertRedirects(
            self.client.get("/signup/?next=/r/1/v/1/%3Fwrite%3D1%23write"),
            "/r/1/v/1/?write=1#write",
            fetch_redirect_response=False,
        )

    def test_consent_union_and_withdrawal(self):
        def post(action, **kw):
            return self.guest.post(self.action, dict(action=action, **kw)).status_code

        def check(codes):
            self.assertEqual(milestones(self.home, self.p)["places"], codes)
            response = self.anon.get(self.home.get_absolute_url())
            self.assertEqual(response.context["places"], codes)
            self.assertContains(response, 'class="support-reach"', count=int(bool(codes)))

        n = Note.objects.create(
            page=self.p, family=self.other.family, result="TEST", kind="success", country="FR"
        )
        check([])
        self.assertEqual(post("support_place", support_country="CN", aggregate="yes"), 404)
        self.assertEqual(post("star"), 302)
        self.assertContains(self.guest.get(self.url), 'name="support_country"')
        self.assertEqual(post("support_place", support_country="CN"), 400)
        self.assertEqual(post("support_place", support_country="TW", aggregate="yes"), 400)
        check([])
        self.assertEqual(post("support_place", support_country="FR", aggregate="yes"), 302)
        check(["FR"])
        self.assertEqual(post("share_note_place", id=n.pk, aggregate="yes"), 302)
        check(["FR"])
        self.assertEqual(post("forget_place"), 302)
        check(["FR"])
        self.assertEqual(post("support_place", support_country="CN", aggregate="yes"), 302)
        check(["CN", "FR"])
        self.assertEqual(post("forget_note_place", id=n.pk), 302)
        check(["CN"])
        self.assertEqual(post("unstar"), 302)
        self.assertEqual(post("star"), 302)
        check([])
        self.assertEqual(post("share_note_place", id=n.pk, aggregate="yes"), 302)
        n.hidden = True
        n.save(update_fields=["hidden"])
        check([])

    def test_reaction_only_uses_this_like(self):
        from . import places
        from .cheers import POINTS, distance
        from .models import SupportOrigin

        self.assertTrue(POINTS.keys() <= places.COUNTRIES.keys())
        self.assertTrue(
            all(-90 <= lat <= 90 and -180 <= lon <= 180 for lat, lon in POINTS.values())
        )
        self.assertEqual(distance("FR", "CN"), 8000)
        self.assertEqual(distance("US", "CN"), distance("CN", "US"))
        for other in ("", "CN", "ZZ", "SS", "TW"):
            self.assertIsNone(distance("CN", other))

        def react(action, **kw):
            return self.guest.post(
                self.action,
                dict(action=action, **kw),
                HTTP_X_ALBUM_REACTION="1",
                HTTP_ACCEPT_LANGUAGE="zh-CN",
            )

        # Even an approved French cooking letter cannot supply a new like's origin.
        Note.objects.create(
            page=self.p,
            family=self.other.family,
            result="TEST",
            kind="success",
            country="FR",
            share_origin=True,
        )
        for kwargs in (dict(support_country="FR"), dict(aggregate="yes", support_country="XX")):
            self.assertEqual(react("star_with_place", **kwargs).status_code, 400)
        self.assertFalse(self.p.book.stars.exists())
        self.assertEqual(
            react("star", support_country="FR").json()["feedback"]["title"], "谢谢你的喜欢！"
        )
        self.assertIsNone(react("star").json()["feedback"])
        self.assertFalse(SupportOrigin.objects.exists())
        self.assertIsNone(react("unstar").json()["feedback"])
        data = react("star_with_place", support_country="FR", aggregate="yes").json()
        self.assertEqual(data["feedback"]["title"], "你的喜欢跨越了约8,000公里！")
        self.assertEqual(data["stars"], 1)
        self.assertEqual(SupportOrigin.objects.get().country, "FR")
        self.assertIsNone(
            react("star_with_place", support_country="CN", aggregate="yes").json()["feedback"]
        )
        self.assertEqual(SupportOrigin.objects.get().country, "FR")
        self.assertFalse(react("unstar").json()["liked"])
        self.assertFalse(SupportOrigin.objects.exists())
        self.home.blocked.add(self.other.family)
        self.assertEqual(
            react("star_with_place", support_country="FR", aggregate="yes").status_code, 404
        )
        self.assertFalse(self.p.book.stars.exists())

    def test_thanks_languages(self):
        from django.utils.translation import override

        from .cheers import thanks
        from .locales import LANGUAGES

        doc = dict(country="CN", relation="爸爸")
        titles = set()
        for lang, _ in LANGUAGES:
            with override(lang):
                feedback = thanks(doc, "FR")
                self.assertNotIn("{}", feedback["title"])
                titles.add(feedback["title"])
                if lang.startswith("zh"):
                    self.assertIn("爸爸要是知道了", feedback["detail"])
                    self.assertNotIn(
                        "妈妈", thanks(dict(country="CN", relation="邻居"), "CN")["detail"]
                    )
        self.assertEqual(len(titles), len(LANGUAGES))
