import json

from django.core.management.base import BaseCommand

from forms import jobs


class Command(BaseCommand):
    help = "Print queue depth, oldest waiting job age, recent failures and stuck jobs as JSON."

    def handle(self, *args: object, **options: object) -> None:
        self.stdout.write(json.dumps(jobs.queue_stats(), indent=2))
