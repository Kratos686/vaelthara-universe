import json
from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand

from apps.characters.models import Character
from apps.lore.models import LoreEntry
from apps.publications.models import Publication
from apps.world.models import Location


CONTENT_DIR = Path(__file__).resolve().parents[5] / "frontend" / "data"


class Command(BaseCommand):
    help = "Import the approved public prototype records once; existing records are left unchanged."

    def handle(self, *args, **options):
        counts = {
            "characters": self.import_characters(),
            "locations": self.import_locations(),
            "lore entries": self.import_lore(),
            "publications": self.import_publications(),
        }
        for label, count in counts.items():
            self.stdout.write(f"{label}: {count} new")

    def load(self, filename):
        with (CONTENT_DIR / filename).open(encoding="utf-8") as content_file:
            return json.load(content_file)

    def import_characters(self):
        count = 0
        for order, record in enumerate(self.load("characters.json")):
            _, created = Character.objects.get_or_create(
                slug=record["id"],
                defaults={
                    "name": record["name"],
                    "title": record["title"],
                    "category": record["category"],
                    "display_order": order,
                    "classification": record["classification"],
                    "proposed": record["proposed"],
                },
            )
            count += int(created)
        return count

    def import_locations(self):
        count = 0
        for order, record in enumerate(self.load("locations.json")):
            _, created = Location.objects.get_or_create(
                slug=record["id"],
                defaults={
                    "name": record["name"],
                    "description": record["description"],
                    "display_order": order,
                    "map_x": record["map_position"]["x"],
                    "map_y": record["map_position"]["y"],
                    "proposed": record["proposed"],
                },
            )
            count += int(created)
        return count

    def import_lore(self):
        count = 0
        for record in self.load("lore.json"):
            _, created = LoreEntry.objects.get_or_create(
                slug=record["id"],
                defaults={
                    "title": record["title"],
                    "category": record["category"],
                    "summary": record["summary"],
                    "content": record["content"],
                    "is_published": record["visibility"] == "public",
                },
            )
            count += int(created)
        return count

    def import_publications(self):
        count = 0
        for record in self.load("publications.json"):
            _, created = Publication.objects.get_or_create(
                slug=record["id"],
                defaults={
                    "title": record["title"],
                    "description": record["description"],
                    "edition": record["edition"],
                    "edition_number": record["edition_number"],
                    "publication_status": record["publication_status"],
                    "release_date": record["release_date"],
                    "planned_price_inr": Decimal(str(record["planned_price_inr"])),
                },
            )
            count += int(created)
        return count
