import hashlib
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from PIL import Image

from . import media
from .archive_media import ArchiveMediaError, write_photo
from .models import Book, Family, Report


@override_settings(PHOTO_BUCKET="", PHOTO_MIN_FREE=0)
class ArchiveMediaTests(TestCase):
    def setUp(self):
        root = self.enterContext(TemporaryDirectory())
        self.enterContext(self.settings(PHOTO_ROOT=Path(root)))
        self.owner = Family.objects.create(manager=User.objects.create(username="one"))
        self.base = media.encode(Image.new("RGB", (80, 80), "blue"), "base")
        self.warm = media.encode(Image.new("RGB", (80, 80), "red"), "warm")
        self.photo = media.fallback(self.owner, self.base, self.warm)
        self.zip = self.enterContext(ZipFile(BytesIO(), "w"))

    def file(self, part):
        return Path(media.local().path(media.path(self.photo.key, part)))

    def export(self):
        return write_photo(self.zip, self.owner.pk, self.photo)

    def prohibit(self, digest):
        Report.objects.create(book=Book.objects.create(family=self.owner), prohibited_digest=digest)

    def test_local_exact_bytes_no_thumbnail_or_key(self):
        self.file("thumb").unlink()
        result = self.export()
        self.assertEqual(self.zip.namelist(), [result["base"], result["warm"]])
        for part in ("base", "warm"):
            data = self.file(part).read_bytes()
            self.assertEqual(self.zip.read(result[part]), data)
            self.assertEqual(result["sha256"][part], hashlib.sha256(data).hexdigest())
        self.assertNotIn(self.photo.key, str(result))

    def test_optional_mask_preserved_and_validated_before_writing(self):
        mask = media.encode(Image.new("RGB", (192, 192), "white"), "mask")
        media.put_local(self.photo.key, {"mask": self.base})
        self.photo.sizes["mask"] = len(self.base)
        with self.assertRaises(ArchiveMediaError):
            self.export()
        self.assertEqual(self.zip.namelist(), [])
        self.file("mask").write_bytes(mask)
        self.photo.sizes["mask"] = len(mask)
        result = self.export()
        self.assertEqual(self.zip.read(result["mask"]), mask)
        self.assertEqual(result["sha256"]["mask"], hashlib.sha256(mask).hexdigest())

    def test_legacy_base_only(self):
        self.photo = media.fallback(self.owner, self.base, None)
        self.photo.checksum = ""
        result = self.export()
        self.assertEqual(self.zip.namelist(), [result["base"]])
        self.assertEqual(self.zip.read(result["base"]), self.file("base").read_bytes())

    def test_invalid_ownership_state_and_key_rejected_before_read(self):
        with patch("kitchen.media.local") as disk:
            for attr, bad in (
                ("family_id", None),
                ("family_id", self.owner.pk + 1),
                ("state", "ready"),
                ("state", "retired"),
                ("key", "../secret"),
                ("key", None),
            ):
                with self.subTest(attr=attr, bad=bad), patch.object(self.photo, attr, bad):
                    with self.assertRaises(ArchiveMediaError):
                        self.export()
            disk.assert_not_called()

    def test_prohibited_even_if_legacy_or_warm(self):
        self.prohibit(self.photo.checksum)
        with patch("kitchen.media.local") as disk:
            self.assertEqual(self.export(), {"unavailable": "prohibited"})
            disk.assert_not_called()
        self.photo.checksum = ""
        self.assertEqual(self.export(), {"unavailable": "prohibited"})
        Report.objects.update(
            prohibited_digest=hashlib.sha256(self.file("warm").read_bytes()).hexdigest()
        )
        self.assertEqual(self.export(), {"unavailable": "prohibited"})
        self.assertEqual(self.zip.namelist(), [])

    def test_missing_linked_damaged_and_oversize(self):
        warm = self.file("warm")
        original = warm.read_bytes()
        other = warm.with_suffix(".other")
        warm.rename(other)
        with self.assertRaises(ArchiveMediaError):
            self.export()
        warm.symlink_to(other)
        with self.assertRaises(ArchiveMediaError):
            self.export()
        warm.unlink()
        for data in (original + b"x", original[:-1], b"x" * len(original)):
            warm.write_bytes(data)
            with self.assertRaises(ArchiveMediaError):
                self.export()
        warm.write_bytes(original)
        self.photo.checksum = "0" * 64
        with self.assertRaises(ArchiveMediaError):
            self.export()
        self.assertEqual(self.zip.namelist(), [])

    @override_settings(PHOTO_BUCKET="private")
    @patch("kitchen.media.s3")
    def test_s3_private_final_objects(self, s3):
        objects = {
            media.path(self.photo.key, part): self.file(part).read_bytes()
            for part in ("base", "warm")
        }

        def read(Bucket, Key):
            self.assertEqual(Bucket, "private")
            data = objects[Key]
            return {"ContentType": "image/jpeg", "ContentLength": len(data), "Body": BytesIO(data)}

        s3.return_value.get_object.side_effect = read
        result = self.export()
        for part in ("base", "warm"):
            self.assertEqual(self.zip.read(result[part]), objects[media.path(self.photo.key, part)])
        s3.return_value.generate_presigned_url.assert_not_called()

    @override_settings(PHOTO_BUCKET="private")
    @patch("kitchen.media.s3")
    def test_s3_failure_no_fallback_or_private_detail(self, s3):
        s3.return_value.get_object.side_effect = OSError(f"private/{self.photo.key}")
        with self.assertRaises(ArchiveMediaError) as caught:
            self.export()
        self.assertNotIn(self.photo.key, str(caught.exception))
        self.assertTrue(caught.exception.__suppress_context__)
        self.assertEqual(self.zip.namelist(), [])
