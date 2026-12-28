"""Opt-in relay verification. Writes synthetic JPEGs to the configured private bucket."""

import json
import os
import secrets
import sys
import tempfile
from pathlib import Path


def exercise():
    from django.conf import settings
    from django.core.files.uploadedfile import SimpleUploadedFile
    from django.core.management import call_command
    from django.test import Client
    from django.test.utils import setup_test_environment

    from kitchen import media, tests

    if not settings.PHOTO_RELAY or settings.PHOTO_BUCKET != sys.argv[1]:
        raise RuntimeError("Expected a matching relay bucket")
    setup_test_environment()
    call_command("migrate", verbosity=0, interactive=False)
    case = tests.Journey()
    case.client = Client()
    case.setUp()
    parts = media.variants(tests.sample_image().read())
    sizes = json.dumps({name: len(data) for name, data in parts.items()})
    url = "/photos/upload/"
    response = case.client.post(url, {"permission": "on", "sizes": sizes})
    case.assertEqual(response.status_code, 200)
    ticket = response.json()
    case.assertEqual(ticket["urls"], {})
    key = ticket["key"]
    print("Synthetic object prefix", media.path(key, "base").rsplit("/", 1)[0], flush=True)
    form = {"permission": "on", "key": key}
    case.assertEqual(case.guest.post(url, form).status_code, 400)
    for part, data in parts.items():
        form[part] = SimpleUploadedFile(part + ".jpg", data, "image/jpeg")
    response = case.client.post(url, form)
    case.assertEqual(response.status_code, 200)
    case.assertEqual(response.json(), {"ready": True})
    case.save(photo_key=key, permission="on")
    image = case.url + "picture/"

    def closed():
        for visitor in (case.anon, case.guest):
            for path in (image, image + "?thumb=1", case.url + "original/"):
                case.assertEqual(visitor.get(path).status_code, 404)

    def visible(client):
        for path, part in [(image, "base"), (image + "?thumb=1", "thumb")]:
            response = client.get(path)
            case.assertEqual(response.status_code, 200)
            case.assertTrue(response.content == parts[part])
            case.assertNotIn("Location", response)
            case.assertIn("no-store", response["Cache-Control"])

    closed()
    visible(case.client)
    case.publish()
    closed()
    item = case.p.book.memories.get()
    case.share_memory(item)
    visible(case.anon)
    visible(case.guest)
    case.client.post(item.get_absolute_url() + "change/", {"action": "hide"})
    closed()
    visible(case.client)
    print("PASS private, recipe-only publication, explicit sharing, withdrawal, owner readback")


if __name__ == "__main__":
    if len(sys.argv) != 2 or not sys.argv[1] or not __debug__:
        raise SystemExit("Pass the target bucket name explicitly")
    with tempfile.TemporaryDirectory() as tmp:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        os.environ.update(
            DJANGO_SETTINGS_MODULE="album.settings",
            DATABASE=str(Path(tmp) / "test.sqlite3"),
            PHOTO_ROOT=str(Path(tmp) / "photos"),
            LOCAL_DEV="1",
            SECRET_KEY=secrets.token_urlsafe(48),
            HOSTS="testserver",
        )
        import django

        django.setup()
        exercise()
