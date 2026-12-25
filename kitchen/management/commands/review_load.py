"""Only aggregate counts. No text, reporter identity, family names or photos."""

from django.core.management.base import BaseCommand
from django.db.models import Count, Min
from django.utils import timezone

from kitchen.community import OPEN
from kitchen.models import LetterReport, Report


class Command(BaseCommand):
    help = "Show open community workload grouped by language and status"

    def handle(self, **kwargs):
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
