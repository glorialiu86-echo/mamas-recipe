import json
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import Client, TestCase
from django.test.utils import CaptureQueriesContext

from . import archive, media
from .models import Book, Confirmation, Correspondence, Family, Note, Page, Report, Tribute
from .tests import sample_image


class FamilyArchive(TestCase):
    url = "/mine/archive/"

    def setUp(self):
        self.home, self.friend, self.other = [
            Family.objects.create(manager=User.objects.create_user("login-" + name), name=name)
            for name in ("我家", "邻家", "远方")
        ]
        self.client.force_login(self.home.manager)
        self.book = Book.objects.create(family=self.home, public=True)
        self.doc = dict(
            title="团圆饭",
            cook="妈妈",
            language="zh",
            pride="她总记得每个人的口味",
            ingredients=[
                dict(name="盐", amount="18", unit="g", original="一小把", basis="estimated")
            ],
            steps=["关火", "焖一会儿"],
            unknown="下次问锅的尺寸",
            highlights=["两代人的饭"],
            country="CN",
            region="上海",
            city="",
            relation="妈妈",
            no_region=False,
            festivals=["春节"],
            cues="闻到香气",
            conditions="砂锅",
            yield_text="三碗",
            substitutes="也可用豆腐",
            storage="趁热吃",
            story="",
        )
        self.live = self.book.pages.create(
            number=1,
            doc=self.doc,
            approved=True,
            translations={"en": ["Dinner"]},
            credits=[{"family": "老师傅"}],
        )
        self.book.pages.create(number=2, doc={**self.doc, "title": "私藏新稿"})
        self.book.memories.create(
            kind="interview",
            text="妈妈说\n<script>bad()</script>",
            translations={"en": ["Her words"]},
        )
        Tribute.objects.create(page=self.live, relation="custom", custom="大女儿")
        Confirmation.record(self.home, "recipe", self.live)
        self.foreign = Page.objects.create(
            book=Book.objects.create(family=self.friend), doc={"title": "NEVER_other"}, number=1
        )
        self.home.stars.add(self.foreign.book)
        Note.objects.create(
            page=self.foreign,
            family=self.home,
            result="我家的尝试",
            kind="attempt",
            practice={"changes": ["少放盐"]},
        )
        self.live.notes.create(family=self.friend, result="谢谢你们", kind="success")
        self.live.notes.create(family=self.friend, result="NEVER_hidden", hidden=True)
        self.live.notes.create(family=self.other, result="NEVER_blocked")
        self.home.blocked.add(self.other)
        thread = Correspondence.objects.create(
            requester=self.friend,
            recipient=self.home,
            page=self.foreign,
            state="closed",
            reason="roots",
        )
        self.incoming = thread.letters.create(sender=self.friend, body="我也想念她")
        thread.letters.create(sender=self.home, body="今年再聚")
        unrelated = Correspondence.objects.create(
            requester=self.friend, recipient=self.other, page=self.live, state="open"
        )
        unrelated.letters.create(sender=self.other, body="NEVER_letter")

    def download(self, **params):
        response = self.client.post(self.url, params)
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response["Cache-Control"])
        self.assertIn("attachment", response["Content-Disposition"])
        raw = b"".join(response.streaming_content)
        self.assertEqual(len(raw), int(response["Content-Length"]))
        with ZipFile(BytesIO(raw)) as result:
            self.assertIsNone(result.testzip())
            return {name: result.read(name) for name in result.namelist()}

    def test_scope_and_fidelity_without_writes(self):
        with CaptureQueriesContext(connection) as queries:
            files = self.download(family=self.friend.pk)
        for q in queries:
            self.assertNotRegex(q["sql"], r"^\s*(INSERT|UPDATE|DELETE|REPLACE)\b")
        self.incoming.refresh_from_db()
        self.assertFalse(self.incoming.opened)
        for file in files.values():
            text = file.decode()
            self.assertNotIn("NEVER_", text)
            self.assertNotIn("login-", text)
            for phrase in (
                "私藏新稿",
                "团圆饭",
                "一小把",
                "18",
                "我家的尝试",
                "少放盐",
                "谢谢你们",
                "妈妈说",
                "我也想念她",
                "今年再聚",
                "Her words",
                "大女儿",
                "老师傅",
                "Dinner",
            ):
                self.assertIn(phrase, text)
        self.assertNotIn(b"<script>", files["index.html"])
        self.assertIn(b"&lt;script&gt;", files["index.html"])
        data = json.loads(files["archive.json"])
        self.assertEqual(data["format"], "mama-family/1")
        self.assertEqual(data["books"][0]["pages"][1]["doc"], self.doc)
        self.assertEqual(data["confirmations"][0]["subject"], self.live.pk)
        self.assertEqual(data["favorites"], [self.foreign.book_id])
        self.assertEqual(len(data["threads"]), 1)
        self.book.public = False
        self.book.save()
        self.assertNotIn("谢谢你们", self.download()["index.html"].decode())

    def test_authorization_and_empty_album(self):
        self.assertEqual(Client().post(self.url).status_code, 302)
        self.assertEqual(self.client.get(self.url).status_code, 405)
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.home.manager)
        self.assertEqual(strict.post(self.url).status_code, 403)
        self.assertNotContains(Client().get(self.home.get_absolute_url()), self.url)
        self.client.force_login(self.other.manager)
        self.assertNotContains(self.client.get(self.home.get_absolute_url()), self.url)
        self.assertEqual(json.loads(self.download()["archive.json"])["books"], [])
        self.client.force_login(User.objects.create_user("no-family"))
        self.assertEqual(self.client.post(self.url).status_code, 404)

    def test_measure_photo_keeps_exact_ingredient_and_version(self):
        draft = self.book.pages.get(number=2)
        draft.doc["ingredients"][0]["name"] = "糖"
        draft.save()
        for page in (self.live, draft, None):
            self.book.memories.create(
                kind="measure",
                portrait=media.fallback(self.home, sample_image().read(), None),
                ingredient_page=page,
                ingredient_number=1 if page else None,
            )
        files = self.download()
        memories = json.loads(files["archive.json"])["books"][0]["memories"][1:]
        self.assertEqual(
            [(m["ingredient_version"], m["ingredient_number"], m["ingredient_name"]) for m in memories],
            [(1, 1, "盐"), (2, 1, "糖"), (None, None, None)],
        )
        for m in memories:
            self.assertIsNone(m["step_version"])
            self.assertIn(m["photo"]["base"], files)
        for filename in ("index.html", "family.txt"):
            text = files[filename].decode()
            self.assertEqual(text.count("v1 · #1 · 盐"), 1)
            self.assertEqual(text.count("v2 · #1 · 糖"), 1)

    def test_media_deduplication_failure_and_ban(self):
        photo = media.fallback(self.home, sample_image().read(), None)
        other = media.fallback(self.friend, sample_image().read(), None)
        self.live.notes.filter(hidden=False).update(picture=other)
        self.book.pages.update(portrait=photo)
        self.book.memories.create(kind="photo", portrait=photo, step_page=self.live, step_number=2)
        files = self.download()
        self.assertEqual(len(files), 4)
        book = json.loads(files["archive.json"])["books"][0]
        self.assertEqual(book["memories"][1]["step_version"], 1)
        self.assertEqual(book["memories"][1]["photo"], book["pages"][0]["photo"])
        self.assertNotIn(other.key, str(files))
        self.book.pages.update(portrait=other)
        self.assertEqual(self.client.post(self.url).status_code, 503)
        self.book.pages.update(portrait=photo)
        media.local().delete(media.path(photo.key, "base"))
        self.assertEqual(self.client.post(self.url).status_code, 503)
        Report.objects.create(book=self.book, prohibited_digest=photo.checksum)
        files = self.download()
        self.assertEqual(len(files), 3)
        self.assertIn(b"prohibited", files["archive.json"])

    def test_busy_and_manager_change(self):
        with archive._builder:
            response = self.client.post(self.url)
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response["Retry-After"], "10")
        with patch("kitchen.archive.render_to_string") as template:

            def reassign(*args):
                Family.objects.filter(pk=self.home.pk).update(
                    manager=User.objects.create_user("new")
                )
                return "stop"

            template.side_effect = reassign
            self.assertEqual(self.client.post(self.url).status_code, 404)

    def test_private_batch_and_retry(self):
        root = Path(self.enterContext(TemporaryDirectory()))

        def run(name, *options):
            call_command("family_archives", str(root / name), *options, stdout=StringIO())

        run("all", "--all")
        for family in (self.home, self.friend, self.other):
            path = root / "all" / f"family-{family.pk}.zip"
            self.assertEqual(path.stat().st_mode & 0o077, 0)
            with ZipFile(path) as z:
                data = json.loads(z.read("archive.json"))
                self.assertEqual(family.pk, data["family"]["id"])
                self.assertEqual(len(data["books"]), family.books.count())
                if family != self.home:
                    self.assertNotIn("私藏新稿", str(data))
        with self.assertRaises(CommandError):
            run("all", "--all")
        self.friend.manager.is_active = False
        self.friend.manager.save()
        with self.assertRaises(CommandError):
            run("retry", "--family", str(self.home.pk), "--family", str(self.friend.pk))
        self.assertEqual(
            [f.name for f in (root / "retry").iterdir()], [f"family-{self.home.pk}.zip"]
        )

    def test_s3_download_of_sent_photo(self):
        from moto import mock_aws

        photo = media.fallback(self.home, sample_image().read(), None)
        self.home.note_set.update(picture=photo)
        key = media.path(photo.key, "base")
        with media.local().open(key) as source:
            original = source.read()
        with (
            mock_aws(),
            self.settings(
                PHOTO_BUCKET="test-household",
                PHOTO_ENDPOINT="https://s3.amazonaws.com",
                PHOTO_STYLE="path",
                PHOTO_REGION="us-east-1",
                PHOTO_ACCESS_KEY="fake",
                PHOTO_SECRET_KEY="fake",
            ),
        ):
            client = media.s3()
            client.create_bucket(Bucket="test-household")
            client.put_object(
                Bucket="test-household", Key=key, Body=original, ContentType="image/jpeg"
            )
            files = self.download()
            entry = json.loads(files["archive.json"])["sent"][0]
            self.assertEqual(files[entry["photo"]["base"]], original)
            self.assertNotIn(key.encode(), files["index.html"])
            client.delete_object(Bucket="test-household", Key=key)
            self.assertEqual(self.client.post(self.url).status_code, 503)
