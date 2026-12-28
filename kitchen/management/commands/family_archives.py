"""Prepare private ZIPs on an operator-controlled encrypted volume. No delivery."""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile, ZipFile

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils.translation import override

from kitchen.archive import write_archive
from kitchen.archive_media import ArchiveMediaError
from kitchen.models import Family


class Command(BaseCommand):
    help = "Create one private ZIP per household in a new directory. Does not send mail."

    def add_arguments(self, parser):
        parser.add_argument("destination", type=Path)
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument("--family", action="append", type=int)
        group.add_argument("--all", action="store_true")
        parser.add_argument("--language", choices=dict(settings.LANGUAGES), default="en")

    def handle(self, *args, **options):
        destination = options["destination"]
        try:
            destination.mkdir(mode=0o700)
        except OSError as error:
            raise CommandError("Use a new directory on private encrypted storage.") from error
        selected = set(options["family"] or [])
        families = Family.objects.order_by("pk")
        if selected:
            families = families.filter(pk__in=selected)
        # Close the SQLite cursor before reading any media.
        targets = list(families.values_list("pk", "manager_id"))
        failures = selected.difference(pk for pk, _ in targets)
        with override(options["language"]):
            for pk, manager in targets:
                try:
                    with NamedTemporaryFile(dir=destination) as output:
                        write_archive(output, pk, manager)
                        output.flush()
                        with ZipFile(output) as archive:
                            if archive.testzip() is not None:
                                raise BadZipFile
                        # Publish only a complete, tested ZIP without replacing any existing file.
                        os.link(output.name, destination / f"family-{pk}.zip")
                except (ArchiveMediaError, OSError, BadZipFile, Family.DoesNotExist):
                    failures.add(pk)
        if failures:
            raise CommandError(
                "Not prepared, review these family IDs: " + ", ".join(map(str, sorted(failures)))
            )
        self.stdout.write(f"Prepared {len(targets)} private archives. Nothing sent.")
