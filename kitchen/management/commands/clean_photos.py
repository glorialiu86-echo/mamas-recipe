from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from kitchen import cover_cache, media
from kitchen.models import Portrait


class Command(BaseCommand):
    help = "Review unreferenced uploads older than 24 hours. Stop writers before --apply."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        rows = Portrait.objects.filter(
            created__lt=timezone.now() - timedelta(days=1), page=None, note=None, memory=None
        )
        self.stdout.write(f"Unreferenced photos: {rows.count()}")
        if options["apply"]:
            for item in rows.iterator():
                for part in item.sizes:
                    key = media.path(item.key, part)
                    if settings.PHOTO_BUCKET:
                        media.s3().delete_object(Bucket=settings.PHOTO_BUCKET, Key=key)
                    else:
                        media.local().delete(key)
                cover_cache.discard(item.key)
                item.delete()
