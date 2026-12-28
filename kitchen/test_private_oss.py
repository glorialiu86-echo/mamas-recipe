"""Exercise the signed object flow and the album's independent consent decisions."""

import json
from io import BytesIO
from urllib.parse import parse_qs, urlsplit
from zipfile import ZipFile

import requests
from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from moto import mock_aws

from . import media
from .models import Family, Page
from .tests import publication, sample_image


@override_settings(
    PHOTO_BUCKET="private-album",
    PHOTO_ENDPOINT="https://s3.amazonaws.com",
    PHOTO_STYLE="path",
    PHOTO_REGION="us-east-1",
    PHOTO_ACCESS_KEY="fake",
    PHOTO_SECRET_KEY="fake",
)
class PrivateAlbum(TestCase):
    story = "小时候只有我知道的锅边故事"

    def setUp(self):
        cache.clear()
        self.enterContext(mock_aws())
        media.s3().create_bucket(Bucket="private-album")
        self.neighbor = Client()
        self.visitors = (self.neighbor, Client())
        for client, name in [(self.client, "owner"), (self.neighbor, "neighbor")]:
            user = User.objects.create_user(name)
            Family.objects.create(manager=user, name=name)
            client.force_login(user)

    def upload(self):
        parts = media.variants(sample_image().read())
        sizes = json.dumps({name: len(data) for name, data in parts.items()})
        ticket = self.client.post("/photos/upload/", {"sizes": sizes}).json()
        for name, data in parts.items():
            response = requests.put(
                ticket["urls"][name], data=data, headers={"Content-Type": "image/jpeg"}, timeout=5
            )
            self.assertEqual(response.status_code, 200)
        confirm = {"key": ticket["key"]}
        self.assertEqual(self.neighbor.post("/photos/upload/", confirm).status_code, 400)
        self.assertEqual(self.client.post("/photos/upload/", confirm).json(), {"ready": True})
        return ticket["key"], parts

    def assert_photo(self, client, path, data):
        response = client.get(path)
        self.assertEqual(response.status_code, 302)
        query = parse_qs(urlsplit(response.url).query)
        self.assertIn("X-Amz-Signature", query)
        self.assertEqual(query["X-Amz-Expires"], ["60"])
        self.assertEqual(requests.get(response.url, timeout=5).content, data)
        unsigned = response.url.split("?", 1)[0]
        self.assertEqual(requests.get(unsigned, timeout=5).status_code, 403)

    def assert_closed(self, *paths):
        for client in self.visitors:
            for path in paths:
                with self.subTest(path=path, client=client):
                    self.assertEqual(client.get(path).status_code, 404)

    def archive(self, client, family_id):
        response = client.post("/mine/archive/", {"family": family_id})
        self.assertEqual(response.status_code, 200)
        with ZipFile(BytesIO(b"".join(response.streaming_content))) as archive:
            return {name: archive.read(name) for name in archive.namelist()}

    def test_private_public_and_withdrawn(self):
        key, parts = self.upload()
        form = dict(
            title="家里的饺子",
            cook="妈妈",
            relation="妈妈",
            pride="她记得每个人的口味",
            language="zh",
            country="CN",
            region="浙江省",
            ingredients="盐 | 少许 | 未知",
            steps="待家人示范",
            cues="未知",
            conditions="未测量",
            base=0,
            story=self.story,
            photo_key=key,
        )
        self.neighbor.post("/record/", form)
        self.assertFalse(Page.objects.exists())
        self.assertEqual(self.client.post("/record/", form).status_code, 302)
        page = Page.objects.get()
        url = page.get_absolute_url()
        story = page.book.memories.get(kind="story").get_absolute_url()
        photo = page.book.memories.get(portrait=page.portrait).get_absolute_url()
        image = photo + "image/"
        cover = url + "picture/"
        original = url + "original/"
        export = url + "export/"
        album = page.book.get_absolute_url() + "memories/"
        self.assert_closed(url, export, original, cover, image, photo, story)
        self.assertEqual(self.neighbor.get(album).status_code, 404)
        self.assertContains(self.client.get(story), self.story)
        self.assert_photo(self.client, original, parts["base"])

        self.client.post(url + "action/", publication(self.client, page))
        self.assert_photo(self.neighbor, image, parts["base"])
        self.client.post(photo + "change/", {"action": "hide"})
        self.assert_closed(original, cover, image, photo, story)
        for visitor in self.visitors:
            self.assertNotContains(visitor.get(url), self.story)
            document = visitor.get(export).json()
            self.assertNotIn(self.story, str(document))
            self.assertNotIn(key, str(document))

        for item in (photo, story):
            change = item + "change/"
            preview = self.client.post(change, {"action": "preview"})
            publish = {"action": "publish", "token": preview.context["token"]}
            self.assertEqual(self.neighbor.post(change, publish).status_code, 404)
            self.assertEqual(self.client.post(change, publish).status_code, 302)
        for visitor in self.visitors:
            self.assertContains(visitor.get(story), self.story)
            self.assert_photo(visitor, image, parts["base"])
            self.assert_photo(visitor, cover + "?thumb=1", parts["thumb"])
        self.assert_closed(original)

        # Revocation stops issuance of new URLs. Existing signatures have a short lifetime.
        for item in (photo, story):
            self.assertEqual(
                self.client.post(item + "change/", {"action": "hide"}).status_code, 302
            )
        self.assert_closed(original, cover, cover + "?thumb=1", image, photo, story)
        self.assertNotContains(self.neighbor.get(url), self.story)
        self.client.post(url + "action/", {"action": "withdraw"})
        self.assert_closed(url, export, original, cover, image, photo, story)
        self.assert_photo(self.client, image, parts["base"])
        self.assertContains(self.client.get(story), self.story)

        family_id = page.book.family_id
        foreign = self.archive(self.neighbor, family_id)
        self.assertEqual(json.loads(foreign["archive.json"])["books"], [])
        self.assertNotIn(parts["base"], foreign.values())
        self.assertNotIn(self.story, str(json.loads(foreign["archive.json"])))
        own = self.archive(self.client, family_id)
        book = json.loads(own["archive.json"])["books"][0]
        self.assertIn(self.story, [item["text"] for item in book["memories"]])
        self.assertEqual(own[book["pages"][0]["photo"]["base"]], parts["base"])
