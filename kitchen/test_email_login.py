import re
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.test import Client, TestCase

from .email_login import challenge
from .models import Family


class EmailLogin(TestCase):
    def setUp(self):
        cache.clear()
        self.address = "Parent+1@Example.com"
        self.fields = dict(
            username=self.address,
            nickname="小栗子",
            password1="Lunch-Z71!tigers",
            password2="Lunch-Z71!tigers",
            family="Test",
            country="CN",
            authority="on",
        )

    def request_code(self):
        response = self.client.post("/signup/code/", {"username": self.address})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.exists())
        self.assertEqual(mail.outbox[-1].to, [self.address.lower()])
        self.fields["code"] = re.search(r"[0-9]{6}", mail.outbox[-1].body).group()
        self.assertNotContains(response, self.fields["code"])
        return challenge(response.wsgi_request, self.address.lower())

    def test_signup_login(self):
        token = self.request_code()
        blank = self.client.post("/signup/", dict(self.fields, nickname=""))
        self.assertEqual(blank.status_code, 200)
        self.assertIn("nickname", blank.context["form"].errors)
        bad = self.client.post("/signup/", dict(self.fields, password2="bad"))
        self.assertEqual(bad.status_code, 200)
        self.assertFalse(User.objects.exists())
        self.assertEqual(self.client.post("/signup/", self.fields).status_code, 302)
        user = User.objects.get()
        self.assertIsNone(cache.get(token))
        self.assertEqual(user.email, self.address.lower())
        family = Family.objects.get()
        self.assertEqual(family.manager, user)
        self.assertEqual(family.nickname, self.fields["nickname"])
        self.client.post("/logout/")
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertEqual(len(mail.outbox), 1)
        mail.outbox.clear()
        login = dict(username=self.address.upper(), password="wrong")
        self.assertEqual(self.client.post("/login/", login).status_code, 200)
        login["password"] = self.fields["password1"]
        self.assertEqual(self.client.post("/login/", login).status_code, 302)
        self.assertEqual(self.client.session["_auth_user_id"], str(user.pk))
        self.assertEqual(mail.outbox, [])
        self.client.post("/logout/")
        self.assertEqual(self.client.post("/signup/", self.fields).status_code, 200)
        self.assertEqual(User.objects.count(), 1)

    def test_wrong_browser_address_expiry(self):
        token = self.request_code()
        self.assertEqual(Client().post("/signup/", self.fields).status_code, 200)
        self.client.post("/signup/", dict(self.fields, username="other@example.org"))
        self.client.post("/signup/", dict(self.fields, code=""))
        cache.delete(token)
        self.client.post("/signup/", self.fields)
        self.assertFalse(User.objects.exists())
        self.assertFalse(Family.objects.exists())

    def test_attempt_limit(self):
        self.request_code()
        bad = "000001" if self.fields["code"] == "000000" else "000000"
        for _ in range(5):
            self.client.post("/signup/", dict(self.fields, code=bad))
        self.client.post("/signup/", self.fields)
        self.assertFalse(User.objects.exists())

    def test_delivery(self):
        path = "/signup/code/"
        self.assertEqual(self.client.post(path, {"username": "visitor"}).status_code, 400)
        self.assertEqual(self.client.post(path, {"username": "invalid@localhost"}).status_code, 400)
        data = {"username": self.address}
        self.assertEqual(Client(enforce_csrf_checks=True).post(path, data).status_code, 403)
        with patch("kitchen.email_login.deliver", side_effect=TimeoutError):
            self.assertEqual(self.client.post(path, data).status_code, 503)
        self.request_code()
        self.assertEqual(self.client.post(path, data).status_code, 429)
        self.assertEqual(len(mail.outbox), 1)

    def test_legacy_login(self):
        password = self.fields["password1"]
        user = User.objects.create_user(username="FamilyOld", password=password)
        self.client.post("/login/", {"username": user.username, "password": password})
        self.assertEqual(self.client.session["_auth_user_id"], str(user.pk))
