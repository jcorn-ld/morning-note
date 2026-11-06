"""
Manual trigger for the morning run. The scheduler in web/scheduler.py calls the same function.
"""

from django.core.management.base import BaseCommand

from multiplier.jobs.morning_run import run_morning


class Command(BaseCommand):
	help = "Warm every cache the dashboard reads (prices, news, theses, AI reads) and stamp the run time."

	def handle(self, *args, **options):
		finished = run_morning()
		if finished is None:
			self.stdout.write(self.style.WARNING("refresh_brief: another run is in progress; skipped"))
		else:
			self.stdout.write(self.style.SUCCESS(f"refresh_brief: caches warm as of {finished:%Y-%m-%d %H:%M} ET"))
