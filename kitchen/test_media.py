from datetime import timedelta

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from . import media
from .models import Book, Family, Portrait
from .tests import sample_image


class Storage(TestCase):
    def test_fallback_decodes_one_original_at_a_time(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event
        from unittest.mock import patch

        from PIL import Image

        from .forms import photo

        first, second, release = Event(), Event(), Event()
        entered = Event()
        original = Image.open
        samples = [sample_image(), sample_image()]
        thumb = media.variants(sample_image().read())["thumb"]

        def pause(file, **kwargs):
            if file is samples[0]:
                first.set()
                self.assertTrue(release.wait(5))
            elif file is samples[1]:
                second.set()
            return original(file, **kwargs)

        def another():
            entered.set()
            return photo(samples[1])

        with ThreadPoolExecutor(3) as pool, patch("kitchen.forms.Image.open", side_effect=pause):
            a = pool.submit(photo, samples[0])
            try:
                self.assertTrue(first.wait(2))
                b = pool.submit(another)
                self.assertTrue(entered.wait(2))
                # Small JPEGs already prepared on the phone can still be checked.
                pool.submit(media.validate_jpeg, thumb, "thumb").result(timeout=2)
                self.assertFalse(second.wait(0.1))
            finally:
                release.set()
            self.assertEqual(a.result(timeout=2), b.result(timeout=2))
            self.assertTrue(second.is_set())

    def test_fallback_rejects_oversize_before_loading_pixels(self):
        from unittest.mock import patch

        from .forms import photo

        with patch("kitchen.forms.Image.open") as opened:
            image = opened.return_value.__enter__.return_value
            image.width, image.height = 5001, 5000
            with self.assertRaises(ValidationError):
                photo(sample_image())
            image.thumbnail.assert_not_called()

    def test_webp_fallback_stops_before_full_decode(self):
        from io import BytesIO
        from unittest.mock import patch

        from django.core.files.uploadedfile import SimpleUploadedFile
        from PIL import Image

        from .forms import photo

        def upload(width):
            data = BytesIO()
            Image.new("RGB", (width, 2000), "orange").save(data, "WEBP", lossless=True)
            # The decoder must use the actual format even if the file is mislabeled.
            return SimpleUploadedFile("test.jpg", data.getvalue(), "image/jpeg")

        large = upload(4001)
        with patch("PIL.WebPImagePlugin.WebPImageFile.load") as load:
            with self.assertRaisesRegex(ValidationError, "WebP"):
                photo(large)
            load.assert_not_called()
        with Image.open(BytesIO(photo(upload(4000)))) as result:
            self.assertEqual(result.size, (1440, 720))

    def test_private_pixels_under_transparency_stay_hidden(self):
        from io import BytesIO

        from django.core.files.uploadedfile import SimpleUploadedFile
        from PIL import Image

        from .forms import photo

        for mode in ("RGBA", "P", "LA", "RGB"):
            source = Image.new(mode, (96, 64))
            if mode == "P":
                source.putpalette([255, 0, 0])
                source.info["transparency"] = 0
            if mode == "RGB":
                source.info["transparency"] = (0, 0, 0)
            data = BytesIO()
            metadata = Image.Exif()
            metadata[274] = 6
            source.save(data, "PNG", exif=metadata)
            upload = SimpleUploadedFile("test.png", data.getvalue(), "image/png")
            with self.subTest(mode=mode), Image.open(BytesIO(photo(upload))) as result:
                self.assertEqual(result.size, (64, 96))
                self.assertFalse(result.getexif())
                self.assertEqual(result.getpixel((32, 32)), (255, 255, 255))

    def test_scope_limits_and_retirement(self):
        family = Family.objects.create(manager=User.objects.create(username="one"), name="family")
        other = Family.objects.create(manager=User.objects.create(username="two"), name="other")
        sizes = {"base": 100, "thumb": 50}
        with self.assertRaises(ValueError):
            media.reserve(family, dict(sizes, thumb=100001))
        with override_settings(PHOTO_CAP=149), self.assertRaises(ValidationError):
            media.reserve(family, sizes)
        with override_settings(PHOTO_PROJECT_CAP=149), self.assertRaises(ValidationError):
            media.reserve(other, sizes)
        row = media.reserve(family, sizes)
        with override_settings(PHOTO_PROJECT_CAP=299), self.assertRaises(ValidationError):
            media.reserve(other, sizes)
        with override_settings(PHOTO_DAILY=1), self.assertRaises(ValidationError):
            media.reserve(family, sizes)
        row.state = "ready"
        row.save()
        with self.assertRaises(ValidationError):
            media.claim(other, row.key)
        media.claim(family, row.key)
        with self.assertRaises(ValidationError):
            media.claim(family, row.key)
        kept = media.fallback(family, sample_image().read(), None)
        Book.objects.create(family=family).memories.create(kind="photo", portrait=kept)
        Portrait.objects.update(created=timezone.now() - timedelta(days=2))
        call_command("clean_photos")
        self.assertEqual(Portrait.objects.count(), 2)
        call_command("clean_photos", apply=True)
        self.assertEqual(Portrait.objects.get(), kept)
        self.assertTrue(media.local().exists(media.path(kept.key, "base")))

    def test_dedicated_credentials_only(self):
        with self.assertRaises(ValueError):
            media.client("https://bucket.invalid", "auto", "path", "", "")
        with self.assertRaises(ValueError):
            media.client("http://bucket.invalid", "auto", "path", "test", "test")

    def test_host_isolation(self):
        from unittest.mock import patch

        from ops import preflight

        env = dict(
            HOSTS="album.example.org",
            SECRET_KEY="a" * 64,
            DATABASE=str(preflight.STATE / "db/album.sqlite3"),
            PHOTO_ROOT=str(preflight.STATE / "media"),
        )
        with patch("pathlib.Path.is_mount", return_value=False), self.assertRaises(SystemExit):
            preflight.check(env)
        with (
            patch("pathlib.Path.is_file", return_value=True),
            patch("ops.preflight.check_volume", return_value=1),
            self.assertRaises(SystemExit),
        ):
            preflight.check(env)
        with (
            patch("pathlib.Path.is_file", return_value=True),
            patch("ops.preflight.check_volume", side_effect=[1, 2]),
        ):
            preflight.check(env)
        for key, value in [
            ("HOSTS", "*"),
            ("DATABASE", "/tmp/other"),
            ("PHOTO_ROOT", "/tmp/other"),
            ("LOCAL_DEV", "1"),
        ]:
            with self.assertRaises(SystemExit):
                preflight.check({**env, key: value})
