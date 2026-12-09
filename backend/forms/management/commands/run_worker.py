from django.core.management.base import BaseCommand

from forms import jobs


class Command(BaseCommand):
    help = "Run the background job worker. Use --once to drain the queue and exit."

    def add_arguments(self, parser) -> None:  # type: ignore[no-untyped-def]
        parser.add_argument("--once", action="store_true")

    def handle(self, *args: object, **options: bool) -> None:
        if options["once"]:
            while jobs.run_one():
                pass
            return
        jobs.run_forever()
