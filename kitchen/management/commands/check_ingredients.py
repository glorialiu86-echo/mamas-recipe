"""Read-only preflight when upgrading an existing installation or changing policy."""

from django.core.management.base import BaseCommand, CommandError

from kitchen.ingredients import Rule, assess
from kitchen.models import Confirmation, Page


class Command(BaseCommand):
    help = "Check older revisions before opening traffic. Never print ingredients or private IDs."

    def handle(self, **options):
        count = 0
        pages = Page.objects.only("doc", "translations", "approved")
        for page in pages.iterator(chunk_size=32):
            rule = assess(page.doc, page.translations)
            if rule == Rule.REJECT:
                count += 1
            elif page.approved and rule != Rule.OK:
                if (
                    rule == Rule.CHECK
                    and Confirmation.objects.filter(purpose="ingredients", subject=page.pk).exists()
                ):
                    continue
                count += 1
        if count:
            raise CommandError(
                f"{count} existing recipe revisions require policy review before release."
            )
        self.stdout.write("Ingredient checks passed")
