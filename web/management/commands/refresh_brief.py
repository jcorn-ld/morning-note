"""
The 7am job. Railway's cron service runs `python manage.py refresh_brief`
against the same DATABASE_URL as the web service.
"""

import sys
from datetime import date

from django.conf import settings
from django.core.management.base import BaseCommand

from web.models import Brief


class Command(BaseCommand):
	help = "Regenerate today's morning brief rows for every position."

	def add_arguments(self, parser):
		parser.add_argument("--as-of", default=date.today().isoformat())
		parser.add_argument("--ticker", default=None, help="Limit to one ticker (useful locally).")

	def handle(self, *args, **options):
		as_of = date.fromisoformat(options["as_of"])
		only = options["ticker"]

		# Recommended flow, each step a call into multiplier.*:
		#   positions = multiplier.data.positions.load(settings.ASSETS_DIR / "positions.csv")
		#   for position in positions:
		#       prices = multiplier.data.prices.daily(position.ticker)
		#       news = multiplier.data.news.latest(position.ticker)
		#       thesis = multiplier.data.theses.load(settings.ASSETS_DIR / "theses", position.ticker)
		#       result = multiplier.analysis.brief.build(position, prices, news, thesis)
		#       Brief.objects.update_or_create(
		#           as_of=as_of, ticker=position.ticker,
		#           defaults={"side": position.side, "summary": result.summary, "payload": result.payload},
		#       )
		written = 0

		self.stdout.write(self.style.SUCCESS(f"refresh_brief {as_of}: wrote {written} rows"))
		# Railway marks a cron run successful only on a clean exit.
		sys.exit(0)
