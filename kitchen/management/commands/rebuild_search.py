from django.core.management.base import BaseCommand
from django.db import transaction

from kitchen.catalog import current_pages, entries
from kitchen.models import Page, SearchTag


class Command(BaseCommand):
    help = "Rebuild structured search tags and SQLite FTS5 from currently public versions."

    @transaction.atomic
    def handle(self, **options):
        SearchTag.objects.all().delete()
        count = 0
        for page in current_pages(Page.objects.select_related("book__family")).iterator(
            chunk_size=64
        ):
            SearchTag.objects.bulk_create(
                [SearchTag(**row) for row in entries(page, include_covers=True)], batch_size=200
            )
            count += 1
        self.stdout.write(f"Indexed {count} public recipes")
