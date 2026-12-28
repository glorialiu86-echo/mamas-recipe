from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from .models import Book, Family, Memory, Note, Page


class ReturnVisits(TestCase):
    def setUp(self):
        self.owner, self.sender, self.muted = [
            Family.objects.create(manager=User.objects.create_user(name), name=name)
            for name in ("owner", "sender", "muted")
        ]
        self.client.force_login(self.owner.manager)
        self.book = Book.objects.create(family=self.owner, public=True)
        self.live = self.version(1, True)

    def version(self, number, approved):
        return Page.objects.create(
            book=self.book,
            number=number,
            approved=approved,
            doc=dict(
                title=f"Dish {number}",
                cook="Mum",
                pride="Proud",
                country="CN",
                region="上海",
                language="en",
                ingredients=[dict(name="Rice", amount="", unit="")],
                steps=["Cook"],
            ),
        )

    def test_draft_links_to_latest_public_version(self):
        latest = self.version(2, True)
        self.version(3, False)
        url = self.owner.get_absolute_url()
        album = self.client.get(url)
        self.assertContains(album, "Dish 3")
        self.assertContains(album, f'href="{latest.get_absolute_url()}">Visitors see v2')
        visitor = Client().get(url)
        self.assertContains(visitor, "Dish 2")
        self.assertNotContains(visitor, "Dish 3")
        self.assertNotContains(visitor, "Visitors see")
        self.book.hidden = True
        self.book.save()
        self.assertNotContains(self.client.get(url), "Visitors see")

    def test_withdrawal_hides_all_memories(self):
        item = Memory.objects.create(book=self.book, public=True, kind="story", text="Dinner")
        action = self.live.get_absolute_url() + "action/"
        response = self.client.post(action, {"action": "withdraw"}, follow=True)
        target = reverse("memories", args=[self.book.pk])
        self.assertNotContains(response, "Separately shared memories")
        self.assertContains(self.client.get(target), "Dinner")
        self.assertEqual(Client().get(item.get_absolute_url()).status_code, 404)
        item.refresh_from_db()
        self.assertFalse(item.public)
        response = self.client.post(action, {"action": "withdraw"}, follow=True)
        self.assertNotContains(response, "Separately shared memories")

    def test_public_inbox_follows_visible_letters_to_their_original_version(self):
        self.owner.blocked.add(self.muted)
        note = Note.objects.create(page=self.live, family=self.sender, kind="attempt", result="OK")
        self.version(2, True)
        self.live.notes.create(family=self.sender, hidden=True)
        self.live.notes.create(family=self.owner)
        self.live.notes.create(family=self.muted)
        self.version(3, False).notes.create(family=self.sender)
        private = self.client.get("/inbox/")
        self.assertContains(private, "No private letters or requests yet.")
        self.assertContains(private, "Public letters received (1)")
        url = "/inbox/?public=1"
        public = self.client.get(url)
        self.assertContains(public, ">OK</p>")
        self.assertContains(public, f'href="{self.live.get_absolute_url()}#letter-{note.pk}"')
        self.assertContains(self.client.get(self.live.get_absolute_url()), f'id="letter-{note.pk}"')
        self.book.public = False
        self.book.save()
        self.assertContains(self.client.get(url), "Public letters received (0)")
        self.client.force_login(self.sender.manager)
        self.assertContains(self.client.get(url), "Public letters received (0)")

    def test_public_inbox_keeps_public_filter_across_pages(self):
        Note.objects.bulk_create(
            [
                Note(page=self.live, family=self.sender, kind="attempt", result=str(i))
                for i in range(21)
            ]
        )
        url = "/inbox/?public=1"
        self.assertContains(self.client.get(url), 'href="?public=1&amp;page=2"')
        self.assertContains(self.client.get(url + "&page=2"), "#letter-", count=1)

    def test_writer_sees_actual_default_location(self):
        self.sender.home_country = "JP"
        self.sender.home_region = "JP-13"
        self.sender.save()
        self.client.force_login(self.sender.manager)
        response = self.client.get(self.live.get_absolute_url() + "?write=1")
        self.assertContains(response, "Write a public letter to this family")
        self.assertContains(response, "defaults to your family location · Japan · Tokyo")
