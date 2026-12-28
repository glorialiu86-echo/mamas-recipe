import hashlib
import json
import time

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count, Sum

from kitchen import catalog, covers, short_provider
from kitchen.models import CoverTranslation, CoverUsage, Page


def reuse_captions():
    """Offline only. Verify the old key locally, never forward the former context."""
    rows = CoverTranslation.objects.select_related("page").filter(
        page__approved=True,
        page__book__public=True,
        page__book__hidden=False,
        target__in=covers.LANGS,
        due=None,
        ready__has_key="title",
    )
    copied = 0
    for row in rows.iterator(chunk_size=100):
        page = row.page
        doc = page.doc
        source = covers.payload(page, row.target)
        legacy = dict(
            source,
            ingredients=[
                i["name"]
                for i in doc.get("ingredients", [])[:8]
                if i.get("name") and len(i["name"]) <= 48
            ],
        )
        if doc.get("highlights"):
            legacy["highlights"] = doc["highlights"]
        old_key = hashlib.sha256(
            ("cover-v1" + json.dumps(legacy, sort_keys=True)).encode()
        ).hexdigest()
        if row.pk != old_key:
            continue
        current = catalog.current_pages(Page.objects.filter(book_id=page.book_id)).first()
        if not current or covers.payload(current, row.target) != source:
            continue
        try:
            ready = covers.validated(
                json.dumps({k: row.ready[k] for k in ("title", "pride")}), source
            )
        except (KeyError, ValueError):
            continue
        _, created = CoverTranslation.objects.get_or_create(
            pk=covers.identity(current, row.target),
            defaults=dict(page=current, target=row.target, ready=ready),
        )
        copied += created
    return copied


class Command(BaseCommand):
    help = "Translate queued public captions only. The web process needs no key."

    def add_arguments(self, parser):
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument("--once", action="store_true")
        mode.add_argument("--stats", action="store_true")
        mode.add_argument(
            "--reuse", action="store_true", help="Copy verified legacy captions locally."
        )
        mode.add_argument(
            "--warm",
            choices=sorted(covers.LANGS),
            help="Queue recent public covers for one language and exit.",
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=18,
            help="Number of recent public covers to inspect with --warm (1–18).",
        )

    def handle(self, *args, **options):
        if options["reuse"]:
            self.stdout.write(f"Reused {reuse_captions()} captions.")
            return
        if target := options["warm"]:
            if not settings.COVER_QUEUE or not 1 <= options["limit"] <= 18:
                raise CommandError("Enable the card queue and set a limit between 1 and 18.")
            pages = catalog.current_pages(Page.objects.select_related("book")).order_by("-pk")[
                : options["limit"]
            ]
            result = covers.lookup(pages, target)
            pending = sum(v is None for v in result.values())
            self.stdout.write(f"{target}: checked {len(pages)} public covers, {pending} pending.")
            return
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
