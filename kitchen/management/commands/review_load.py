"""Only aggregate counts. No text, reporter identity, family names or photos."""

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count, Min
from django.utils import timezone

from kitchen import safety
from kitchen.community import OPEN
from kitchen.models import (
    CoverTranslation,
    Family,
    LetterReport,
    Memory,
    Note,
    Page,
    Report,
    Tribute,
)


class Command(BaseCommand):
    help = "Show open community workload grouped by language and status"

    def add_arguments(self, parser):
        parser.add_argument(
            "--preflight",
            action="store_true",
            help="Locally count prohibited legacy content before opening traffic",
        )

    def handle(self, **kwargs):
        if kwargs.get("preflight"):
            count = 0
            for model, fields in [
                (Family, ("name",)),
                (Page, ("doc", "credits", "translations")),
                (Memory, ("text", "translations")),
                (Note, ("changes", "result", "city", "region", "practice")),
                (Tribute, ("custom", "labels")),
                (CoverTranslation, ("ready",)),
            ]:
                for values in model.objects.values_list(*fields).iterator(chunk_size=32):
                    count += safety.evaluate(values)[0] == safety.Decision.BLOCK
            if count:
                raise CommandError(f"{count} records require safety review before release.")
            self.stdout.write("Local text preflight passed")

        now = timezone.now()
        rows = (
            Report.objects.filter(state__in=OPEN, resolved=False)
            .values("language", "state")
            .annotate(total=Count("pk"), oldest=Min("created"))
            .order_by("oldest")
        )
        self.stdout.write("language state count oldest_hours")
        for row in rows:
            age = (now - row["oldest"]).total_seconds() / 3600
            self.stdout.write(
                f"{row['language'] or 'operator'} {row['state']} {row['total']} {age:.1f}"
            )
        self.stdout.write(
            f"Private letter reports (operator only) {LetterReport.objects.filter(resolved=False).count()}"
        )
