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

    def test_sender_can_remove_after_recipe_withdrawal(self):
        from .models import Confirmation

        self.guest.post(
            self.action,
            dict(
                action="note",
                kind="success",
                result="MY LETTER",
                image=tests.sample_image(),
            ),
        )
        note = Note.objects.get()
        photo = note.picture
        image = self.url + f"picture/{note.pk}/"
        self.assertEqual(self.anon.get(image).status_code, 200)
        self.client.post(self.action, {"action": "withdraw"})
        remove = f"/mine/letters/{note.pk}/remove/"
        outbox = "/inbox/sent/"
        page = self.guest.get(outbox)
        self.assertContains(page, remove)
        self.assertContains(page, "MY LETTER")
        for private in (
            self.p.doc["title"],
            self.home.name,
            self.url,
            note.get_absolute_url(),
            image,
        ):
            self.assertNotContains(page, private)
        self.assertEqual(self.guest.get(remove).status_code, 405)
        self.assertEqual(self.client.post(remove).status_code, 404)
        self.assertEqual(self.anon.post(remove).status_code, 302)
        self.assertTrue(Note.objects.filter(pk=note.pk).exists())
        self.assertEqual(self.guest.post(remove).status_code, 302)
        self.assertEqual(self.guest.post(remove).status_code, 404)
        photo.refresh_from_db()
        self.assertEqual(photo.state, "retired")
        self.assertTrue(
            Confirmation.objects.filter(
                family=self.other.family, purpose="photo-withdrawn", subject=photo.pk
            ).exists()
        )
        self.publish()
        self.assertEqual(self.anon.get(image).status_code, 404)
        self.assertEqual(self.anon.get(note.get_absolute_url()).status_code, 404)
        self.assertEqual(self.anon.get(self.url + "export/").json()["responses"], [])
        self.assertEqual(milestones(self.home)["success"], 0)

    def test_sender_controls_stay_private_for_blocked_and_held_letters(self):
        from . import community

        sender = self.other.family
        self.p.book.family.blocked.add(sender)
        sender.blocked.add(self.home)
        note = Note.objects.create(page=self.p, family=sender, kind="issue", result="OWN NOTE")
        outbox = "/inbox/sent/"
        remove = f"/mine/letters/{note.pk}/remove/"
        page = self.guest.get(outbox)
        self.assertContains(page, remove)
        self.assertNotContains(page, self.p.doc["title"])
        note.hidden = True
        note.save()
        case = community.file_case(note, "held", "test")
        sender.blocked.clear()
        self.home.blocked.clear()
        self.assertContains(self.guest.get(outbox), remove)
        self.assertNotContains(self.guest.get(outbox), self.p.doc["title"])
        self.assertEqual(self.guest.post(remove).status_code, 302)
        case.refresh_from_db()
        self.assertTrue(case.resolved)
        self.assertEqual(case.state, "cancelled")
        self.assertFalse(Note.objects.filter(pk=note.pk).exists())

    def test_private_outbox_is_scoped_to_sender_and_page(self):
        from .models import Book

        sender = self.other.family
        book = Book.objects.create(family=sender, public=True)
        book.pages.create(number=1, approved=True, doc=self.p.doc)
        notes = [
            Note.objects.create(
                page=self.p,
                family=sender,
                kind="attempt",
                result=f"ONLY THE SENDER {i}",
                hidden=True,
            )
            for i in range(7)
        ]
        shelf = sender.get_absolute_url()
        for client in (self.anon, self.client):
            for sent in (1, 2):
                response = client.get(shelf, {"sent": sent})
                self.assertNotContains(response, "ONLY THE SENDER")
                self.assertNotContains(response, "/mine/letters/")
        self.assertEqual(self.anon.get("/inbox/sent/").status_code, 302)
        self.assertNotContains(self.client.get("/inbox/sent/"), "ONLY THE SENDER")
        self.assertNotContains(self.guest.get(shelf), "ONLY THE SENDER")
        response = self.guest.get("/inbox/sent/", {"sent": 2})
        self.assertContains(response, "ONLY THE SENDER 0")
        self.assertNotContains(response, "ONLY THE SENDER 6")
        self.assertRedirects(
            self.guest.post(f"/mine/letters/{notes[0].pk}/remove/", {"sent": "2"}),
            "/inbox/sent/?sent=2#my-letters",
            fetch_redirect_response=False,
        )
        self.assertEqual(Note.objects.filter(family=sender).count(), 6)

    def test_only_an_explicit_success_counts(self):
        reply = dict(action="note", result="TEST")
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
        self.assertContains(self.guest.get("/inbox/sent/"), path)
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
        self.assertNotContains(self.guest.get("/inbox/sent/"), path)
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
        self.assertNotContains(self.guest.get("/inbox/sent/"), path)

    def test_signup_never_sends_guests_offsite(self):
        self.assertRedirects(self.client.get("/signup/?next=//example.org"), "/")
        self.assertRedirects(
            self.client.get("/signup/?next=/r/1/v/1/%3Fwrite%3D1%23write"),
            "/r/1/v/1/?write=1#write",
            fetch_redirect_response=False,
        )

    def test_public_reach_and_withdrawal(self):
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
        self.assertNotContains(self.guest.get(self.url), 'name="support_country"')
        check([])
        self.assertEqual(post("unstar"), 302)
        self.guest.post("/mine/location/", dict(country="CN", region="CN-BJ"))
        self.assertEqual(post("star"), 302)
        check(["CN"])
        self.guest.post(
            self.action,
            dict(action="note", kind="success", result="second", country="FR"),
        )
        n = Note.objects.latest("id")
        check(["CN", "FR"])
        self.assertEqual(post("unstar"), 302)
        check(["FR"])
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
        self.assertFalse(self.p.book.stars.exists())
        self.assertEqual(
            react("star", support_country="FR").json()["feedback"]["title"],
            "妈妈说不定会高兴得多吃一碗饭！",
        )
        self.assertIsNone(react("star").json()["feedback"])
        self.assertFalse(SupportOrigin.objects.exists())
        self.assertIsNone(react("unstar").json()["feedback"])
        self.home.home_country = "CN"
        self.home.home_region = "CN-SH"
        self.home.save(update_fields=["home_country", "home_region"])
        self.guest.post("/mine/location/", dict(country="FR"))
        data = react("star").json()
        self.assertEqual(data["feedback"]["title"], "你的喜欢跨越了约8,000公里！")
        self.assertEqual(data["stars"], 1)
        self.assertEqual(SupportOrigin.objects.get().country, "FR")
        self.assertIsNone(react("star").json()["feedback"])
        self.assertFalse(react("unstar").json()["liked"])
        for a, b in [("", "CN-SH"), ("CN-BJ", ""), ("CN-BJ", "CN-BJ")]:
            self.assertIsNone(distance("CN", "CN", a, b))
        self.guest.post("/mine/location/", dict(country="CN", region="CN-BJ"))
        self.assertIn("公里", react("star").json()["feedback"]["title"])
        react("unstar")
        self.assertFalse(SupportOrigin.objects.exists())
        self.home.blocked.add(self.other.family)
        self.assertEqual(react("star").status_code, 404)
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
                    self.assertIn("爸爸说不定", thanks(doc, "CN")["title"])
                    self.assertNotIn(
                        "妈妈", thanks(dict(country="CN", relation="邻居"), "CN")["title"]
                    )
        self.assertEqual(len(titles), len(LANGUAGES))
