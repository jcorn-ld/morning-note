"""
Controllers. Each view parses the request, calls into `multiplier.*`, and renders.
No data fetching, math, or LLM calls belong here.
"""

import logging

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render

from multiplier.charting.ohlc import retrieve_daily_bars
from multiplier.data.positions import get_positions
from web.models import Brief


def _latest_as_of():
	row = Brief.objects.order_by("-as_of").values("as_of").first()
	return row["as_of"] if row else None


def index(request):
	as_of = _latest_as_of()
	positions = get_positions()
	positions.sort(key=lambda position: position.symbol)
	context = {
		"as_of": as_of,
		"positions": positions,
		"default_ticker": positions[0].symbol if positions else "SPY",
	}
	return render(request, "web/index.html", context)


def position_panel(request, ticker):
	"""HTMX target: re-renders the thesis/news panel for one ticker."""
	ticker = ticker.upper()
	as_of = _latest_as_of()
	brief = Brief.objects.filter(as_of=as_of, ticker=ticker).first() if as_of else None
	# Recommended: thesis = multiplier.data.theses.load(settings.ASSETS_DIR / "theses", ticker)
	# Recommended: news = multiplier.data.news.latest(ticker)
	context = {
		"ticker": ticker,
		"brief": brief,
		"thesis": None,
		"news": [],
	}
	return render(request, "web/partials/position_panel.html", context)


def ohlc_json(request, ticker):
	"""
	Lightweight Charts data contract: a list of
	{"time": "YYYY-MM-DD", "open", "high", "low", "close", "volume"} sorted ascending.
	"""
	ticker = ticker.upper()
	try:
		bars = retrieve_daily_bars(ticker)
	except Exception:
		logging.exception(f'daily bars failed for {ticker}')
		bars = []
	return JsonResponse(bars, safe=False)
