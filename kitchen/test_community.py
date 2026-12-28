from datetime import timedelta

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.utils import timezone

from . import media, tests
from .models import Correspondence, Note, Report, Steward


class Community(TestCase):
    save = tests.Journey.save
    publish = tests.Journey.publish

    def setUp(self):
        tests.Journey.setUp(self)
        self.op = Client()
        self.op.force_login(
            User.objects.create(username="operator", is_superuser=True, is_staff=True)
        )
        self.volunteer = Client()
        self.helper = User.objects.create(username="steward")
        self.volunteer.force_login(self.helper)
        self.grant = Steward.objects.create(
            user=self.helper, language="zh", expires=timezone.now() + timedelta(hours=1)
        )

    def case(self):
        return f"/community/case/{Report.objects.latest('pk').pk}/"

    def submit(self):
        return self.client.post(self.url + "action/", tests.publication(self.client,self.p))

    def report(self):
        return self.anon.post(
            f"/community/report/page/{self.p.pk}/", dict(reason="confidential detail")
        )

    def test_private_hold_and_appeal(self):
        self.save(pride="亲手写下 https://example.org", story="never show my memory")
        self.submit()
        self.submit()
        self.assertEqual(Report.objects.get().state, "held")
        self.assertEqual(self.anon.get(self.url).status_code, 404)
        self.assertNotContains(self.volunteer.get("/community/"), "example.org")
        self.assertNotContains(self.op.get("/community/"), "never show my memory")
        self.assertContains(self.op.get("/community/"), "example.org")
        self.assertEqual(
            self.guest.post(self.case(), dict(action="appeal", text="no")).status_code, 404
        )
        self.client.post(self.case(), dict(action="appeal", text="my explanation"))
        self.assertContains(self.op.get("/community/"), "my explanation")
        self.op.post(self.case(), dict(action="clear", text="checked"))
        self.assertEqual(self.anon.get(self.url).status_code, 404)
        self.publish()
        self.assertContains(self.anon.get(self.url), "example.org")
        self.assertEqual(len(Report.objects.get().history), 3)

    def test_volunteer_and_removal(self):
        self.save()
        self.publish()
        self.report()
        self.report()
        self.assertEqual(Report.objects.count(), 1)
        self.assertEqual(self.anon.get(self.url).status_code, 200)
        view = self.volunteer.get("/community/")
        self.assertContains(view, self.url)
        self.assertNotContains(view, "confidential detail")
        self.assertEqual(self.volunteer.get("/admin/").status_code, 302)
        self.assertEqual(
            self.volunteer.post(self.case(), dict(action="remove", text="no")).status_code, 404
        )
        self.grant.language = "es"
        self.grant.save()
        self.assertNotContains(self.volunteer.get("/community/"), self.url)
        self.assertEqual(self.volunteer.post(self.case(), dict(action="escalate")).status_code, 404)
        self.grant.language = "zh"
        self.grant.expires = timezone.now()
        self.grant.save()
        self.assertEqual(self.volunteer.post(self.case(), dict(action="escalate")).status_code, 404)
        self.grant.expires = timezone.now() + timedelta(days=1)
        self.grant.save()
        self.volunteer.post(self.case(), dict(action="escalate"))
        self.assertEqual(Report.objects.get().state, "escalated")
        self.op.post(self.case(), dict(action="remove", text="rights"))
        self.submit()
        for tail in ("", "card/", "export/"):
            self.assertEqual(self.anon.get(self.url + tail).status_code, 404)
        self.assertNotContains(self.client.get("/community/"), "confidential detail")
        self.client.post(self.case(), dict(action="appeal", text="permission"))
        self.op.post(self.case(), dict(action="clear", text="thanks"))
        self.assertEqual(self.anon.get(self.url).status_code, 404)
        self.publish()

    def test_withdrawal_revokes_review(self):
        self.save()
        self.publish()
        self.report()
        self.client.post(self.url + "action/", dict(action="withdraw"))
        self.assertNotContains(self.volunteer.get("/community/"), self.url)
        self.assertNotContains(self.op.get("/community/"), "confidential detail")
        self.assertEqual(self.volunteer.post(self.case(), dict(action="escalate")).status_code, 404)
        self.op.post(self.case(), dict(action="clear"))
        self.assertEqual(Report.objects.get().state, "obsolete")
        self.assertEqual(self.anon.get(self.url).status_code, 404)

    def test_block_stops_existing_and_new_contact(self):
        self.save()
        self.publish()
        path = self.guest.post(self.url + "request/", dict(reason="thanks")).url
        self.client.post(path, dict(action="accept"))
        self.guest.post(f"/community/block/{self.home.pk}/")
        self.assertEqual(Correspondence.objects.get().state, "closed")
        self.assertEqual(
            self.client.post(path, dict(action="write", body="forbidden")).status_code, 409
        )
        self.assertEqual(
            self.guest.post(self.url + "request/", dict(reason="thanks")).status_code, 404
        )
        self.assertNotContains(self.guest.get("/"), self.url)
        self.assertContains(self.anon.get("/"), self.url)
        self.assertEqual(
            self.guest.post(self.url + "action/", dict(action="star")).status_code, 404
        )
        self.guest.post(f"/community/block/{self.home.pk}/", dict(undo=1))
        self.assertContains(self.guest.get("/"), self.url)
        self.assertEqual(Correspondence.objects.get().state, "closed")

    def test_flagged_image_and_private_album(self):
        self.save()
        self.publish()
        book = self.p.book

        def picture():
            obj = media.fallback(self.home, tests.sample_image().read(), None)
            return book.memories.create(kind="photo", portrait=obj)

        item = picture()
        item.public = True
        item.save()
        url = item.get_absolute_url() + "image/"
        self.anon.post(f"/community/report/memory/{item.pk}/", dict(reason="picture"))
        self.assertEqual(self.volunteer.get(self.case() + "photo/").status_code, 404)
        self.assertEqual(self.op.get(self.case() + "photo/").status_code, 200)
        self.op.post(self.case(), dict(action="remove", text="consent", image=1))
        self.assertEqual(self.anon.get(url).status_code, 404)
        self.assertEqual(self.op.get(self.case() + "photo/").status_code, 404)
        item = picture()
        path = item.get_absolute_url() + "change/"
        token = self.client.post(path, dict(action="preview")).context["token"]
        self.client.post(path, dict(action="publish", token=token))
        self.assertEqual(Report.objects.latest("pk").reason, "image")
        self.assertEqual(self.anon.get(item.get_absolute_url()).status_code, 404)
        self.client.post(self.case(), dict(action="cancel"))
        self.assertEqual(self.op.get(self.case() + "photo/").status_code, 404)

    def test_hidden_note_excluded_and_duplicate_collapsed(self):
        self.save()
        self.publish()
        for _ in range(2):
            self.guest.post(
                self.url + "action/",
                dict(action="note", kind="success", result="send crypto"),
            )
        note = Note.objects.get()
        self.assertTrue(note.hidden)
        self.assertNotContains(self.anon.get(self.url + "export/"), "send crypto")
        self.op.post(self.case(), dict(action="clear", text="ok"))
        self.assertEqual(self.anon.get(note.get_absolute_url()).status_code, 404)
        self.guest.post(self.case(), dict(action="share"))
        self.assertEqual(self.anon.get(note.get_absolute_url()).status_code, 200)
        self.anon.post(f"/community/report/note/{note.pk}/", dict(reason="spam"))
        self.op.post(self.case(), dict(action="remove", text="spam"))
        self.assertEqual(self.anon.get(note.get_absolute_url()).status_code, 404)
        self.assertEqual(self.anon.get(self.url).status_code, 200)

    def test_rate_and_file(self):
        self.save()
        self.publish()
        for _ in range(8):
            self.assertEqual(self.report().status_code, 302)
        self.assertEqual(self.report().status_code, 429)
        with self.assertRaises(ValueError):
            media.validate_jpeg(media.variants(tests.sample_image().read())["base"][:-5], "base")

    def test_receipt_and_unchanged_memory_removal(self):
        self.save()
        self.publish()
        item = self.p.book.memories.create(text="private family quote", kind="story", public=True)
        self.anon.post(f"/community/report/memory/{item.pk}/", dict(reason="private detail"))
        self.op.post(self.case(), dict(action="remove", text="consent"))
        receipt = self.anon.get("/community/receipts/")
        self.assertContains(receipt, f"#{Report.objects.get().pk} ")
        self.assertNotContains(receipt, "private detail")
        self.assertNotContains(
            self.guest.get("/community/receipts/"), f"#{Report.objects.get().pk} "
        )
        path = item.get_absolute_url() + "change/"
        self.client.post(path, dict(action="hide"))
        token = self.client.post(path, dict(action="preview")).context["token"]
        self.client.post(path, dict(action="publish", token=token))
        self.assertEqual(self.anon.get(item.get_absolute_url()).status_code, 404)

    def test_invalid_document_and_high_rate(self):
        self.save()
        publish = tests.publication(self.client, self.p)
        self.p.doc["steps"] = [{"unexpected": True}]
        self.p.save()
        self.assertEqual(self.client.post(self.url + "action/", publish).status_code, 400)
        self.p.refresh_from_db()
        self.assertFalse(self.p.approved)
        self.save()
        self.publish()
        for i in range(13):
            self.guest.post(
                self.url + "action/",
                dict(action="note", kind="issue", result=f"Question {i}"),
            )
        self.assertEqual(Report.objects.get().reason, "burst")
        self.assertEqual(Note.objects.filter(hidden=True).count(), 1)

    def test_disagreement_alone_does_not_hide_a_recipe(self):
        self.save()
        self.publish()
        path = f"/community/report/page/{self.p.pk}/"
        self.anon.post(path, {"reason": "Our family makes the same thing elsewhere."})
        self.assertEqual(self.anon.get(self.url).status_code, 200)
        self.anon.post(path, {"hostility": "1", "reason": "Please look at this personal attack."})
        self.assertIn("歧视或攻击", Report.objects.get().reason)
        self.assertEqual(self.anon.get(self.url).status_code, 200)
        self.assertNotContains(self.volunteer.get("/community/"), "personal attack.")
