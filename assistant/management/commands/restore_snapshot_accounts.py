import sqlite3
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils.dateparse import parse_datetime


class Command(BaseCommand):
    help = "Restore only account identities from a private SQLite copy; defaults to a count-only dry run."

    def add_arguments(self, parser):
        parser.add_argument("snapshot", type=Path)
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        source = options["snapshot"].resolve()
        if not source.is_file():
            raise CommandError("Snapshot does not exist.")
        try:
            with sqlite3.connect(f"{source.as_uri()}?mode=ro", uri=True) as snapshot:
                rows = snapshot.execute(
                    "SELECT username, is_active, date_joined FROM auth_user ORDER BY id"
                ).fetchall()
        except sqlite3.Error:
            raise CommandError("Cannot read account identities from this snapshot.") from None
        if not options["apply"]:
            self.stdout.write(f"Dry run: {len(rows)} account identities found. No data written.")
            return
        if connection.vendor != "postgresql":
            raise CommandError("Applying the restore requires the designated private PostgreSQL target.")
        model = get_user_model()
        with transaction.atomic():
            if not rows:
                raise CommandError("No account identities found.")
            if model.objects.exists():
                raise CommandError("Restore requires an empty target account table.")
            for username, is_active, date_joined in rows:
                user = model(username=username, is_active=bool(is_active), is_staff=False, is_superuser=False)
                joined = parse_datetime(date_joined) if date_joined else None
                if joined and joined.tzinfo is not None:
                    user.date_joined = joined
                user.set_unusable_password()
                user.save(force_insert=True)
        self.stdout.write(f"Restored {len(rows)} account identities. Verified owners need new passwords.")
