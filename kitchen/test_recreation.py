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
        self.guest.post(self.action, dict(reply, kind="success", country="ES"))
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
