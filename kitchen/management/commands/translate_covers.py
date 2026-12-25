import time

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count, Sum

from kitchen import covers, short_provider
from kitchen.models import CoverUsage


class Command(BaseCommand):
    help = "Translate queued public captions only. The web process needs no key."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")
        parser.add_argument("--stats", action="store_true")

    def handle(self, *args, **options):
        if options["stats"]:
            for row in CoverUsage.objects.values("model", "target", "status").annotate(
                calls=Count("pk"),
                inputs=Sum("input_tokens"),
                outputs=Sum("output_tokens"),
                micro_yuan=Sum("micro_yuan"),
            ):
                self.stdout.write(str(row))
            return
        if settings.COVER_DAILY_FEN <= 0 or settings.COVER_RPM <= 0:
            raise CommandError("Set a positive card budget and rate first.")
        try:
            short_provider.credentials()
        except Exception:
            raise CommandError(
                "Check the private Beijing credentials file and permissions."
            ) from None
        while True:
            done = covers.run_one()
            if options["once"]:
                break
            if not done:
                time.sleep(1)
