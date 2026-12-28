from io import BytesIO
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import RequestFactory, TestCase
from PIL import Image

from . import media, photo_revision
from .models import Family, Portrait, Report


class RevisionPhotos(TestCase):
    def setUp(self):
        self.owner = Family.objects.create(manager=User.objects.create(username="chef"))
        self.other = Family.objects.create(manager=User.objects.create(username="neighbour"))
        self.book = self.owner.books.create(public=True)
        self.page = self.book.pages.create(
            approved=True,
            number=1,
            doc={"ingredients": [{"name": "A"}, {"name": "B"}], "steps": ["Mix"]},
        )
        base = media.encode(Image.new("RGB", (80, 80), "blue"), "base")
        warm = media.encode(Image.new("RGB", (80, 80), "orange"), "warm")
        self.ingredient = self.book.memories.create(
            ingredient_page=self.page,
            ingredient_number=2,
            kind="measure",
            portrait=media.fallback(self.owner, base, warm),
        )
        self.step = self.book.memories.create(
            step_page=self.page,
            step_number=1,
            kind="photo",
            portrait=media.fallback(self.owner, warm, None),
            public=True,
        )
        self.choices = {
            row["slot"]: row for row in photo_revision.previews(self.request(), self.page)
        }

    def request(self, *items, actor=None):
        request = RequestFactory().post("/", {"prior_photo": list(items)})
        request.user = actor or self.owner.manager
        return request

    def choice(self, slot, number=1, share=None):
        row = self.choices[slot]
        public = row["public"] if share is None else share
        return f"{row['id']}:{number}:{int(public)}:{row['token']}"

    def test_matching_rows_keep_photos_and_visibility_after_removing_first_ingredient(self):
        doc = {"ingredients": [{"name": "B"}], "steps": ["Stir"]}
        request = self.request(self.choice("ingredient"), self.choice("step"))
        result = photo_revision.carry(request, self.page, doc, {})
        new, share = result["ingredient", 1]
        self.assertFalse(share)
        self.assertTrue(result["step", 1][1])
        old = self.ingredient.portrait
        self.assertNotEqual(new.pk, old.pk)
        self.assertNotEqual(new.key, old.key)
        self.assertEqual(new.state, "claimed")
        self.assertEqual(new.checksum, old.checksum)
        for part in ("base", "thumb", "warm"):
            with media.local().open(media.path(old.key, part)) as original:
                with media.local().open(media.path(new.key, part)) as copied:
                    self.assertEqual(original.read(), copied.read())
        explicit = self.request(self.choice("ingredient", share=True))
        self.assertTrue(photo_revision.carry(explicit, self.page, doc, {})["ingredient", 1][1])
        self.ingredient.refresh_from_db()
        self.assertFalse(self.ingredient.public)
        self.assertEqual(self.ingredient.ingredient_number, 2)

    def test_deleted_replaced_foreign_or_changed_photo(self):
        choice = self.choice("step")
        self.assertEqual(photo_revision.carry(self.request(), self.page, {}, {}), {})
        for request, images in (
            (self.request(choice), {("step", 1): self.ingredient.portrait}),
            (self.request(choice, choice), {}),
            (self.request(choice, actor=self.other.manager), {}),
            (self.request(choice + "x"), {}),
            (self.request(self.choice("step", number=2)), {}),
        ):
            with self.assertRaises(ValidationError):
                photo_revision.carry(request, self.page, self.page.doc, images)
        self.step.revision += 1
        self.step.public = False
        self.step.save()
        with self.assertRaises(ValidationError):
            photo_revision.carry(self.request(choice), self.page, self.page.doc, {})
        self.assertEqual(Portrait.objects.count(), 2)

    def test_quotas_integrity_and_ownership(self):
        source = self.ingredient.portrait
        with self.assertRaises(ValidationError):
            photo_revision.copy_photo(self.other, source)
        for setting in ("PHOTO_DAILY", "PHOTO_CAP", "PHOTO_PROJECT_CAP"):
            with self.settings(**{setting: 1}), self.assertRaises(ValidationError):
                photo_revision.copy_photo(self.owner, source)
        with patch.object(source, "checksum", "wrong"), self.assertRaises(ValidationError):
            photo_revision.copy_photo(self.owner, source)
        Report.objects.create(book=self.book, prohibited_digest=source.checksum)
        with self.assertRaises(ValidationError):
            photo_revision.copy_photo(self.owner, source)
        self.assertEqual(Portrait.objects.count(), 2)

    def test_bucket_and_socket_use_private_copies(self):
        source = self.ingredient.portrait
        objects = {}
        for part in source.sizes:
            key = media.path(source.key, part)
            with media.local().open(key) as stream:
                objects[key] = stream.read()

        def fetch(Bucket, Key):
            body = objects[Key]
            return dict(Body=BytesIO(body), ContentLength=len(body), ContentType="image/jpeg")

        with self.settings(PHOTO_BUCKET="test"), patch.object(media, "s3") as storage:
            storage.return_value.get_object.side_effect = fetch
            new = photo_revision.copy_photo(self.owner, source)
            for part in source.sizes:
                storage.return_value.put_object.assert_any_call(
                    Bucket="test",
                    Key=media.path(new.key, part),
                    Body=objects[media.path(source.key, part)],
                    ContentType="image/jpeg",
                    CacheControl="private, no-store",
                )
