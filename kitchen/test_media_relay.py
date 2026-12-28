import io
import json
from unittest.mock import patch

from botocore.exceptions import ClientError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from . import media, tests
from .models import Portrait


@override_settings(
    PHOTO_BUCKET="private",
    PHOTO_ENDPOINT="https://oss.example.org",
    PHOTO_STYLE="virtual",
    PHOTO_RELAY=True,
)
class PhotoRelay(TestCase):
    save = tests.Journey.save
    publish = tests.Journey.publish
    share_memory = tests.Journey.share_memory
    upload = "/photos/upload/"

    def setUp(self):
        tests.Journey.setUp(self)
        self.parts = media.variants(tests.sample_image().read())
        self.objects = {}
        stub = patch("kitchen.media.s3")
        self.storage = stub.start().return_value
        self.addCleanup(stub.stop)
        self.storage.put_object.side_effect = self.put
        self.storage.get_object.side_effect = self.get

    def put(self, *, Bucket, Key, Body, ContentType, CacheControl):
        self.assertEqual(Bucket, "private")
        self.assertEqual(ContentType, "image/jpeg")
        self.assertEqual(CacheControl, "private, no-store")
        self.objects[Key] = Body

    def get(self, *, Bucket, Key):
        self.assertEqual(Bucket, "private")
        data = self.objects[Key]
        return dict(Body=io.BytesIO(data), ContentType="image/jpeg", ContentLength=len(data))

    def reserve(self):
        sizes = json.dumps({k: len(v) for k, v in self.parts.items()})
        return self.client.post(self.upload, dict(sizes=sizes))

    def finish(self, key, **replace):
        files = {
            k: SimpleUploadedFile(k + ".jpg", v, "image/jpeg")
            for k, v in {**self.parts, **replace}.items()
        }
        return self.client.post(self.upload, dict(key=key, **files))

    def test_prepared_private_cover_and_thumbnail_without_storage_reads(self):
        from . import cover_cache
        from .test_cover_render import mask

        self.parts["mask"] = mask((0, 0, 85, 192))
        key = self.reserve().json()["key"]
        self.assertEqual(self.finish(key).json(), {"ready": True})
        self.assertFalse(cover_cache.path(key, "base").exists())
        with self.captureOnCommitCallbacks(execute=True):
            self.save(photo_key=key)
        self.storage.get_object.reset_mock()
        picture = self.url + "picture/"
        for suffix in ("?cover=1", "?thumb=1&cover=1"):
            self.assertEqual(self.anon.get(picture + suffix).status_code, 404)
            result = self.client.get(picture + suffix)
            self.assertEqual(result["Content-Type"], "image/webp")
            self.assertEqual(result.content[8:12], b"WEBP")
        self.storage.get_object.assert_not_called()
        cover_cache.discard(key)
        self.assertEqual(self.client.get(picture + "?cover=1").content, self.parts["base"])

    def test_replacing_and_removing_cover_evicts_only_superseded_images(self):
        from . import cover_cache
        from .test_cover_render import mask

        self.parts["mask"] = mask((0, 0, 85, 192))

        def upload():
            key = self.reserve().json()["key"]
            self.assertEqual(self.finish(key).json(), {"ready": True})
            return key

        first = upload()
        with self.captureOnCommitCallbacks(execute=True):
            self.save(photo_key=first)
        book = self.p.book
        edit = f"/r/{book.pk}/edit/"
        second = upload()
        with self.captureOnCommitCallbacks(execute=True):
            result = self.client.post(edit, {**self.form, "base": 1, "photo_key": second})
            self.assertEqual(result.status_code, 302)
            self.assertTrue(cover_cache.path(first, "base").exists())
        for part in ("base", "thumb"):
            self.assertFalse(cover_cache.path(first, part).exists())
            self.assertTrue(cover_cache.path(second, part).exists())
        self.assertEqual(cover_cache.refresh(book.pk), (1, 1))
        self.assertFalse(cover_cache.path(first, "base").exists())
        with self.captureOnCommitCallbacks(execute=True):
            result = self.client.post(edit, {**self.form, "base": 2, "remove": "on"})
            self.assertEqual(result.status_code, 302)
        self.assertFalse(cover_cache.path(second, "base").exists())
        self.assertFalse(cover_cache.path(second, "thumb").exists())
        self.assertIn(media.path(first, "base"), self.objects)

    def test_upload_private_download_and_revocable_public_access(self):
        response = self.reserve()
        self.assertNotIn("oss.example.org", response["Content-Security-Policy"])
        self.assertEqual(response.json()["urls"], {})
        key = response.json()["key"]
        self.assertEqual(self.finish(key).json(), {"ready": True})
        self.assertEqual(self.objects, {media.path(key, k): v for k, v in self.parts.items()})
        self.save(photo_key=key)
        picture = self.url + "picture/"
        self.assertEqual(self.guest.get(picture).status_code, 404)
        self.storage.get_object.assert_not_called()
        private = self.client.get(picture + "?thumb=1")
        self.assertEqual(private.content, self.parts["thumb"])
        self.assertEqual(private["Cache-Control"], "private, no-store")
        download = self.client.get(self.url + "original/")
        self.assertEqual(download.content, self.parts["base"])
        self.assertIn("attachment", download["Content-Disposition"])
        self.publish()
        item = self.p.book.memories.get()
        self.assertTrue(item.public)
        shared = self.anon.get(picture)
        self.assertEqual(shared.content, self.parts["base"])
        self.assertEqual(shared["Cache-Control"], "private, no-store")
        self.assertNotIn("Location", shared)
        self.client.post(item.get_absolute_url() + "change/", dict(action="hide"))
        self.storage.get_object.reset_mock()
        self.assertEqual(self.anon.get(picture).status_code, 404)
        self.storage.get_object.assert_not_called()
        self.storage.generate_presigned_url.assert_not_called()
        self.storage.copy_object.assert_not_called()

    def test_validate_before_write_and_retry_partial_failure(self):
        key = self.reserve().json()["key"]
        invalid = b"x" * len(self.parts["thumb"])
        self.assertEqual(self.finish(key, thumb=invalid).status_code, 400)
        self.storage.put_object.assert_not_called()

        def fail_second(**kwargs):
            if self.objects:
                raise ClientError({"Error": {"Code": "Unavailable"}}, "PutObject")
            self.put(**kwargs)

        self.storage.put_object.side_effect = fail_second
        self.assertEqual(self.finish(key).status_code, 502)
        self.assertEqual(Portrait.objects.get().state, "pending")
        self.storage.put_object.side_effect = self.put
        self.assertEqual(self.finish(key).json(), {"ready": True})
        self.assertEqual(len(self.objects), 2)
        self.save(photo_key=key)
        self.storage.get_object.side_effect = ClientError(
            {"Error": {"Code": "NoSuchKey"}}, "GetObject"
        )
        self.assertEqual(self.client.get(self.url + "picture/").status_code, 404)

    @override_settings(PHOTO_RELAY=False)
    def test_direct_upload_still_uses_staging_urls(self):
        self.storage.generate_presigned_url.return_value = "https://private.oss.example.org/test"
        response = self.reserve()
        self.assertIn("private.oss.example.org", response["Content-Security-Policy"])
        self.assertEqual(set(response.json()["urls"]), set(self.parts))
        for call in self.storage.generate_presigned_url.call_args_list:
            self.assertTrue(call.kwargs["Params"]["Key"].startswith("incoming/"))
