import random
from collections import Counter
from unittest.mock import patch
from xml.etree import ElementTree

from django.contrib.auth.models import User
from django.core.cache import caches
from django.test import Client, TestCase

from . import discovery
from .models import Book, Family

BASE = dict(
    title="TEST",
    cook="Tester",
    language="en",
    country="US",
    region="TEST",
    pride="TEST personal words",
    ingredients=[{"name": "TEST", "amount": "unknown", "unit": ""}],
    steps=["TEST"],
    cues="unknown",
    conditions="unknown",
)


class Discovery(TestCase):
    def setUp(self):
        caches["discovery"].clear()
        self.family = Family.objects.create(manager=User.objects.create_user("test"), name="TEST")

    def add(self, shows=0):
        book = self.family.books.create(public=True, front_shows=shows)
        book.pages.create(number=1, approved=True, doc=BASE)
        return book

    def test_public_only_and_stars_do_not_affect_draw(self):
        books = [self.add(3) for i in range(8)]
        books[1].pages.create(number=2, doc={**BASE, "title": "PRIVATE REVISION"})
        for field in ("hidden", "public"):
            book = self.add()
            Book.objects.filter(pk=book.pk).update(**{field: field == "hidden"})
        with patch("kitchen.discovery.shuffle", wraps=discovery.shuffle) as draw:
            response = self.client.head("/")
            first = list(draw.call_args.args[0])
            books[0].stars.add(self.family)
            books[0].agreements.add(self.family)
            books[0].memories.create(kind="story", text="private note")
            response = self.client.head("/")
            self.assertCountEqual(first, list(draw.call_args.args[0]))
            self.assertEqual(len(first), 8)
            self.assertTrue(all(doc == BASE and not extra for _, _, doc, extra in first))
            books[0].memories.create(public=True, kind="story", text="public note")
            self.client.head("/")
            rows = list(draw.call_args.args[0])
            self.assertEqual(sum(extra for _, _, doc, extra in rows), 1)
            books[0].memories.create(public=True, kind="story", text="more" * 500)
            self.client.head("/")
            self.assertCountEqual(rows, list(draw.call_args.args[0]))
        response = self.client.get("/")
        for forbidden in (
            "PRIVATE REVISION",
            "front_shows",
            "star_count",
            "private note",
            "public note",
            "weight=",
        ):
            self.assertNotContains(response, forbidden)
        self.assertEqual(
            sum(Book.objects.values_list("front_shows", flat=True)), 8 * 3 + discovery.FRONT
        )
        self.assertTrue(all(p.book_id in [b.id for b in books] for p in response.context["cards"]))

    def test_draw_pages_are_stable_but_never_pin_permissions(self):
        books = [self.add() for _ in range(40)]
        home = self.client.get("/")
        token = home.context["draw_token"]
        self.assertTrue(token)

        def fetch(number):
            r = self.client.get("/", dict(draw=token, page=number))
            return [p.book_id for p in r.context["cards"]]

        pages = [fetch(i) for i in (1, 2, 3)]
        self.assertEqual(pages[0], [p.book_id for p in home.context["cards"]])
        self.assertCountEqual(sum(pages, []), [b.id for b in books])
        Book.objects.filter(id=pages[0][0]).update(public=False)
        Book.objects.filter(id=pages[1][0]).update(hidden=True)
        self.assertEqual(fetch(1), pages[0][1:])
        self.assertEqual(fetch(2), pages[1][1:])
        self.assertEqual(fetch(3), pages[2])
        self.assertEqual(sum(Book.objects.values_list("front_shows", flat=True)), discovery.FRONT)
        self.assertNotEqual(self.client.get("/").context["draw_token"], token)

    def test_guarded_opportunities_and_book_level_counter(self):
        veteran = [self.add(100) for _ in range(20)]
        least = self.add(2)
        new = self.add()
        veteran[0].pages.create(number=2, approved=True, doc=BASE)
        cards = self.client.get("/").context["cards"]
        front = [p.book_id for p in cards[: discovery.FRONT]]
        self.assertIn(new.pk, front)
        self.assertIn(least.pk, front)
        self.assertEqual(veteran[0].pages.count(), 2)
        self.assertGreaterEqual(Book.objects.get(pk=veteran[0].pk).front_shows, 100)
        old = list(Book.objects.values_list("front_shows", flat=True))
        self.client.get(self.family.get_absolute_url())
        self.assertEqual(old, list(Book.objects.values_list("front_shows", flat=True)))

    def test_sampling_and_limits(self):
        basic = discovery.weight(BASE, False)
        for field in ("ingredients", "steps", "cues", "conditions"):
            self.assertEqual(discovery.weight({field: BASE[field]}, False), basic)
        self.assertEqual(
            basic,
            discovery.weight(
                {
                    **BASE,
                    "pride": "A" * 180,
                    "steps": ["verbose"] * 100,
                    "conditions": "precise",
                    "cues": "precise",
                },
                False,
            ),
        )
        bonus = discovery.weight(BASE, True)
        self.assertGreater(bonus, basic)
        self.assertLessEqual(bonus, 1.2 * basic)
        for field in ("unknown", "yield_text", "storage", "substitutes"):
            self.assertEqual(bonus, discovery.weight({**BASE, field: "unknown"}, False))
            self.assertEqual(bonus, discovery.weight({**BASE, field: "long" * 200}, True))
        rng = random.Random(13)
        rows = [(1, 2, BASE, False), (2, 2, BASE, True)]
        first = Counter(discovery.shuffle(rows, rng)[0] for _ in range(10000))
        self.assertGreater(first[2], first[1])
        self.assertGreater(first[1], 4400)
        rows = [(i, 0, BASE, False) for i in range(24)] + [(24, 100, BASE, True)]
        draws = [discovery.shuffle(rows, rng) for _ in range(200)]
        self.assertLess(sum(24 in order[:4] for order in draws), 70)
        self.assertTrue(all(len(set(order)) == 25 for order in draws))

    def test_large_draw_has_bounded_work(self):
        old = [self.add(50) for _ in range(215)]
        overlooked = self.add(1)
        unseen = self.add(0)
        ids = discovery.candidates(
            Book.objects.filter(public=True, hidden=False), random.Random(11)
        )
        self.assertLessEqual(len(ids), 198)
        self.assertTrue({overlooked.pk, unseen.pk} <= ids)
        self.assertTrue(ids.intersection(b.pk for b in old))
        cards = self.client.get("/").context["cards"]
        self.assertTrue({overlooked.pk, unseen.pk} <= {p.book_id for p in cards[:4]})


class PublicIndex(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user("owner")
        cls.family = Family.objects.create(manager=cls.owner, name="Test household")
        cls.book = cls.family.books.create(public=True)
        cls.old = cls.book.pages.create(number=1, approved=True, doc=BASE)
        cls.current = cls.book.pages.create(number=2, approved=True, doc=BASE)
        cls.draft = cls.book.pages.create(number=3, doc={**BASE, "title": "Private revision"})
        cls.secret = cls.book.memories.create(kind="story", text="Private story")
        cls.story = cls.book.memories.create(kind="story", public=True, text="Public story")

    def assert_sitemap(self, *pages):
        response = self.client.get("/sitemap.xml", secure=True)
        self.assertEqual(response.status_code, 200)
        root = ElementTree.fromstring(response.content)
        namespace = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
        self.assertEqual(root.tag, namespace + "urlset")
        self.assertCountEqual(
            [node.text for node in root.findall(f"{namespace}url/{namespace}loc")],
            ["https://testserver" + path for path in ("/", "/about/", *pages)],
        )
        self.assertNotContains(response, self.secret.text)
        self.assertNotContains(response, self.draft.doc["title"])

    def test_only_current_public_versions_are_discoverable(self):
        hidden = self.family.books.create(public=True, hidden=True)
        hidden.pages.create(number=1, approved=True, doc=BASE)
        private = self.family.books.create(public=False)
        private.pages.create(number=1, doc=BASE)
        rules = self.client.get("/robots.txt", secure=True)
        self.assertContains(rules, "Sitemap: https://testserver/sitemap.xml")
        self.assertContains(rules, "User-agent: *")
        self.assertNotContains(rules, "Disallow: /")
        current = self.current.get_absolute_url()
        self.assert_sitemap(current)
        for path in ("/", "/about/", current):
            response = self.client.get(path, secure=True)
            self.assertEqual(response.status_code, 200)
            self.assertNotIn("noindex", response.get("X-Robots-Tag", ""))
            self.assertNotContains(response, self.secret.text)
            self.assertNotContains(response, self.draft.doc["title"])
        for path in (current, self.book.get_absolute_url()):
            self.assertContains(
                self.client.get(path, secure=True),
                f'<link rel="canonical" href="https://testserver{current}">',
            )
        for obj in (self.secret, self.draft, hidden, private):
            self.assertEqual(self.client.get(obj.get_absolute_url()).status_code, 404)

    def test_other_pages_are_readable_but_not_indexable(self):
        for path in (
            "/search/",
            "/terms/",
            self.story.get_absolute_url(),
            self.family.get_absolute_url(),
            self.old.get_absolute_url(),
            self.book.get_absolute_url(),
            self.current.get_absolute_url() + "?read=original",
            self.current.get_absolute_url() + "export/",
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn("noindex", response.get("X-Robots-Tag", ""))

    def test_owner_and_withdrawal(self):
        owner = Client()
        owner.force_login(self.owner)
        current = self.current.get_absolute_url()
        for path in ("/", current, self.draft.get_absolute_url(), self.secret.get_absolute_url()):
            response = owner.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertIn("noindex", response.get("X-Robots-Tag", ""))
        self.assert_sitemap(current)
        self.assertEqual(owner.post(current + "action/", {"action": "withdraw"}).status_code, 302)
        self.assert_sitemap()
        for obj in (self.book, self.current, self.old, self.story):
            self.assertEqual(self.client.get(obj.get_absolute_url()).status_code, 404)

    def test_training_preference_only_affects_training_rules(self):
        owner = Client()
        owner.force_login(self.owner)
        settings = "/mine/settings/"
        action = settings + "ai-training/"
        other = Family.objects.create(manager=User.objects.create_user("other"), name="Other")
        book = other.books.create(public=True)
        page = book.pages.create(number=1, approved=True, doc=BASE)
        self.assertTrue(self.family.allow_ai_training)
        self.assertNotContains(owner.get(settings), 'aria-describedby="ai-training-help" checked')
        self.assertEqual(self.client.post(action).status_code, 302)
        self.assertEqual(owner.get(action).status_code, 405)
        self.assertEqual(self.client.get("/robots.txt").content, owner.get("/robots.txt").content)
        before = self.client.get("/sitemap.xml").content
        self.assertRedirects(
            owner.post(action, {"family": other.pk, "allow_ai_training": ["on", "off"]}),
            settings + "#ai-training",
        )
        self.family.refresh_from_db()
        other.refresh_from_db()
        self.assertFalse(self.family.allow_ai_training)
        self.assertTrue(other.allow_ai_training)
        self.assertContains(owner.get(settings), 'aria-describedby="ai-training-help" checked')
        self.assertEqual(self.client.get("/sitemap.xml").content, before)
        self.assertEqual(
            self.client.get(self.current.get_absolute_url())["X-Robots-Tag"], "index, follow"
        )
        self.assertContains(self.client.get(self.current.get_absolute_url()), self.story.text)
        later = self.family.books.create(public=True)
        later.pages.create(number=1, approved=True, doc=BASE)
        training, search = self.client.get("/robots.txt").content.decode().split("User-agent: *")
        for agent in ("GPTBot", "Google-Extended", "ClaudeBot"):
            self.assertIn(f"User-agent: {agent}\n", training)
        self.assertNotIn("Disallow:", search)
        self.assertNotIn("OAI-SearchBot", training)
        self.assertNotIn("PerplexityBot", training)
        self.assertNotIn("Disallow: /\n", training)
        for path in (
            "/$",
            "/?",
            "/search/",
            "/cards/translation/",
            self.family.get_absolute_url(),
            self.book.get_absolute_url(),
            self.story.get_absolute_url(),
            later.get_absolute_url(),
        ):
            self.assertIn(f"Disallow: {path}\n", training)
        self.assertNotIn(book.get_absolute_url(), training)
        self.assertNotIn(other.get_absolute_url(), training)
        note = page.notes.create(family=self.family, kind="attempt", result="Test note")
        rules = self.client.get("/robots.txt")
        self.assertNotContains(rules, book.get_absolute_url())
        self.assertNotContains(rules, note.get_absolute_url())
        self.assertEqual(self.client.get(page.get_absolute_url())["X-Robots-Tag"], "index, follow")
        owner.post(action, {"allow_ai_training": "on"})
        self.assertNotContains(self.client.get("/robots.txt"), "Disallow:")
        self.assertNotContains(owner.get(settings), 'aria-describedby="ai-training-help" checked')

    def test_training_rules_never_list_private_ids(self):
        self.family.allow_ai_training = False
        self.family.save(update_fields=["allow_ai_training"])
        hidden = self.family.books.create(public=True, hidden=True)
        hidden.pages.create(number=1, approved=True, doc=BASE)
        private = self.family.books.create(public=False)
        private.pages.create(number=1, doc=BASE)
        attached = self.book.memories.create(public=True, kind="photo", step_page=self.draft)
        owner = Client()
        owner.force_login(self.owner)
        rules = owner.get("/robots.txt")
        for obj in (self.secret, attached, hidden, private):
            self.assertNotContains(rules, obj.get_absolute_url())
        self.assertEqual(rules.content, self.client.get("/robots.txt").content)
        self.story.public = False
        self.story.save(update_fields=["public"])
        self.assertNotContains(owner.get("/robots.txt"), self.story.get_absolute_url())
        owner.post(self.current.get_absolute_url() + "action/", {"action": "withdraw"})
        self.assertNotContains(self.client.get("/robots.txt"), "Disallow:")
