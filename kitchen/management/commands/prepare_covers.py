from django.core.management.base import BaseCommand

from kitchen import cover_cache
from kitchen.models import Book


class Command(BaseCommand):
    help = "Rebuild only current comic images from a restored album."

    def handle(self, **options):
        total = ready = 0
        books = Book.objects.filter(pages__portrait__sizes__has_key="mask").distinct()
        for pk in books.values_list("pk", flat=True).iterator():
            built, active = cover_cache.refresh(pk)
            ready += built
            total += active
        self.stdout.write(f"Comic covers ready: {ready}/{total}")
