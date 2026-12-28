import io

from django.conf import settings
from django.test import TestCase
from PIL import Image


class BrandPreview(TestCase):
    def test_site_links(self):
        for url in ("/", "/about/", "/spring/"):
            page = self.client.get(url + "?source=private", secure=True)
            self.assertContains(
                page, 'property="og:image" content="https://testserver/static/share.jpg"', count=1
            )
            self.assertContains(
                page, 'name="twitter:image" content="https://testserver/static/share.jpg"'
            )
            self.assertContains(page, 'rel="apple-touch-icon"')
            self.assertContains(page, f'property="og:url" content="https://testserver{url}"')
        for name, size in (
            ("share.jpg", (1200, 630)),
            ("logo-180.png", (180, 180)),
            ("logo-192.png", (192, 192)),
        ):
            with Image.open(settings.BASE_DIR / "static" / name) as asset:
                self.assertEqual(asset.size, size)
                asset.verify()

    def test_favicon(self):
        response = self.client.get("/favicon.ico")
        self.assertEqual(response.status_code, 200)
        with Image.open(io.BytesIO(b"".join(response.streaming_content))) as icon:
            self.assertEqual(icon.ico.sizes(), {(s, s) for s in (16, 32, 48, 64)})
