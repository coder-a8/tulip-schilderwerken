"""Zorg dat een nieuwe of tijdelijke omgeving demo-inhoud heeft.

Bedoeld voor het gratis Render-plan: de database (Postgres) blijft bewaard,
maar de tijdelijke media-map is na iedere herstart leeg. Dit commando vult de
inhoud alleen aan wanneer de database of de media-map leeg is, zodat
klantaanvragen niet worden overschreven.
"""

import os
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand

from core.models import SiteSettings


class Command(BaseCommand):
    help = "Plaatst demo-inhoud als de database of media-map leeg is."

    def handle(self, *args, **options):
        media_root = Path(settings.MEDIA_ROOT)
        has_media = media_root.is_dir() and any(
            path.is_file() for path in media_root.rglob("*")
        )
        has_content = SiteSettings.objects.exists()

        if has_content and has_media:
            self.stdout.write("Bestaande inhoud en media gevonden; seed overgeslagen.")
            return

        reason = "database is leeg" if not has_content else "media-map is leeg"
        self.stdout.write(f"Demo-inhoud wordt geplaatst ({reason}).")
        call_command(
            "seed_demo",
            demo_leads=True,
            password=os.environ.get("DJANGO_ADMIN_PASSWORD", "TulipGroningen2026!"),
            stdout=self.stdout,
            stderr=self.stderr,
        )
