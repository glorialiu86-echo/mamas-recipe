from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import Client, TestCase

from .models import Book, Correspondence, Family, LetterReport, Page, PrivateLetter


class MailTests(TestCase):
    def setUp(self):
        cache.clear()
        self.owner, self.guest, self.outsider = [Client() for _ in range(3)]
        self.families = []
        for index, client in enumerate([self.owner, self.guest, self.outsider]):
            user = User.objects.create_user(f"test-mail-{index}")
            client.force_login(user)
            self.families.append(Family.objects.create(manager=user, name=f"TEST {index}"))
        self.page = self.publish(self.families[0])
        self.path = self.page.get_absolute_url()
        self.invite = self.path + "request/"

    def publish(self, family):
        return Page.objects.create(
            book=Book.objects.create(family=family, public=True),
            number=1,
            approved=True,
            doc={
                "title": "Test only",
                "cook": "Family cook",
                "language": "en",
                "pride": "Proud",
                "steps": [],
                "ingredients": [],
            },
        )

    def request_mail(self):
        return self.guest.post(self.invite, {"reason": "memory"}).url

    def test_request_boundaries(self):
        self.assertEqual(Client().post(self.invite, {"reason": "roots"}).status_code, 302)
        self.assertEqual(self.owner.post(self.invite, {"reason": "roots"}).status_code, 400)
        for payload in [{"reason": "private text"}, {"body": "private", "reason": "roots"}]:
            self.assertEqual(self.guest.post(self.invite, payload).status_code, 400)
        self.assertFalse(Correspondence.objects.exists())
        self.page.approved = False
        self.page.save()
        self.assertEqual(self.guest.post(self.invite, {"reason": "roots"}).status_code, 404)

    def test_pending_single_pair(self):
        url = self.request_mail()
        self.assertEqual(url, self.request_mail())
        other = self.publish(self.families[1])
        self.assertEqual(
            self.owner.post(other.get_absolute_url() + "request/", {"reason": "roots"}).url, url
        )
        self.assertEqual(Correspondence.objects.count(), 1)
        self.assertContains(self.owner.get("/inbox/"), "New request")
        self.assertNotContains(self.outsider.get("/inbox/"), "New request")
        for client in [self.guest, self.owner]:
            self.assertNotContains(client.get(url), 'name="body"')
            self.assertEqual(
                client.post(url, {"action": "write", "body": "secret"}).status_code, 409
            )
        self.assertEqual(self.guest.post(url, {"action": "accept"}).status_code, 404)
        self.assertEqual(self.owner.post(url, {"action": "cancel"}).status_code, 404)
        self.assertEqual(self.owner.post(url, {"action": "decline"}).status_code, 302)
        self.request_mail()
        self.assertEqual(self.owner.post(url, {"action": "accept"}).status_code, 409)
        self.assertFalse(PrivateLetter.objects.exists())

    def test_cancel_and_withdraw(self):
        url = self.request_mail()
        self.guest.post(url, {"action": "cancel"})
        self.assertEqual(self.owner.post(url, {"action": "accept"}).status_code, 409)
        url = self.outsider.post(self.invite, {"reason": "thanks"}).url
        self.owner.post(self.path + "action/", {"action": "withdraw"})
        self.assertNotContains(self.outsider.get(url), "Test only")
        self.assertEqual(self.owner.post(url, {"action": "accept"}).status_code, 409)

    def test_private_letter_isolation(self):
        url = self.request_mail()
        self.owner.post(url, {"action": "accept"})
        for body in ["   ", "x" * 4001]:
            self.assertEqual(
                self.guest.post(url, {"action": "write", "body": body}).status_code, 400
            )
        self.guest.post(url, {"action": "write", "body": "private-secret <b>text</b>"})
        self.assertContains(self.owner.get("/inbox/"), "New mail")
        self.assertEqual(self.outsider.get(url).status_code, 404)
        self.assertEqual(
            self.outsider.post(url, {"action": "write", "body": "third party"}).status_code, 404
        )
        for endpoint in [
            self.path,
            self.path + "export/",
            self.families[0].get_absolute_url(),
            "/",
        ]:
            self.assertNotContains(self.owner.get(endpoint), "private-secret")
        self.assertFalse(PrivateLetter.objects.get().opened)
        self.assertContains(self.owner.get(url), "private-secret &lt;b&gt;")
        self.assertNotContains(self.owner.get("/inbox/"), "New mail")
        self.owner.post(url, {"action": "write", "body": "second letter"})
        self.assertContains(self.guest.get(url), "second letter")
        self.guest.post(url, {"action": "close"})
        for client in [self.guest, self.owner]:
            self.assertEqual(
                client.post(url, {"action": "write", "body": "late letter"}).status_code, 409
            )
            self.assertContains(client.get(url), "second letter")
        self.assertEqual(PrivateLetter.objects.count(), 2)

    def test_report_requires_disclosure_and_incoming_letter(self):
        url = self.request_mail()
        self.owner.post(url, {"action": "accept"})
        self.guest.post(url, {"action": "write", "body": "a letter"})
        data = dict(action="report", letter=PrivateLetter.objects.get().pk)
        self.assertEqual(self.owner.post(url, data).status_code, 404)
        data["disclose"] = "yes"
        self.assertEqual(self.guest.post(url, data).status_code, 404)
        self.assertEqual(self.outsider.post(url, data).status_code, 404)
        self.assertFalse(LetterReport.objects.exists())
        self.owner.post(url, data)
        self.assertEqual(LetterReport.objects.get().letter.body, "a letter")
        self.assertEqual(Correspondence.objects.get().state, "closed")

    def test_request_rate(self):
        for i in range(6):
            family = Family.objects.create(
                manager=User.objects.create_user(f"extra-{i}"), name="TEST"
            )
            page = self.publish(family)
            result = self.guest.post(page.get_absolute_url() + "request/", dict(reason="memory"))
            self.assertEqual(result.status_code, 429 if i == 5 else 302)
