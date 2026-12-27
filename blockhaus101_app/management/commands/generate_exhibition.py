from datetime import date
from typing import Any

from django.core.management.base import BaseCommand

from blockhaus101_app.models import Exhibition


class Command(BaseCommand):
    help = (
        "Generate the exhibition of this week, or of next week when this one is taken. "
        "Does nothing when both weeks already have an exhibition."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--save",
            default=False,
            action="store_true",
            help="Generate the exhibition and save it. Without it, only print the week.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        today = date.today()
        if not options["save"]:
            week = Exhibition.week_to_fill(today)
            if week is None:
                self.stdout.write("This week and next week already have an exhibition.")
            else:
                self.stdout.write(f"Would generate the exhibition from {week[0]} to {week[1]}.")
            return

        exhibition = Exhibition.generate_next(today)
        if exhibition is None:
            self.stdout.write("This week and next week already have an exhibition.")
        else:
            self.stdout.write(
                f"Generated exhibition {exhibition.pk}, "
                f"from {exhibition.startdate} to {exhibition.enddate}."
            )
