from django.apps import AppConfig
from django.conf import settings
from django.db.backends.signals import connection_created


class KitchenConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "kitchen"

    def ready(self):
        from . import catalog  # noqa: F401

        connection_created.connect(limit_database)


def limit_database(sender, connection, **kwargs):
    if connection.vendor == "sqlite":
        with connection.cursor() as cursor:
            size = cursor.execute("PRAGMA page_size").fetchone()[0]
            limit = settings.DB_MAX_BYTES // size
            if limit < 1 or cursor.execute(f"PRAGMA max_page_count={limit}").fetchone()[0] > limit:
                raise RuntimeError("Check database quota")
