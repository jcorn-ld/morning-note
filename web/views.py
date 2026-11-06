"""
Controllers. Each view parses the request, calls into `multiplier.*`, and renders.
No data fetching, math, or LLM calls belong here.
"""

import logging

from django.http import JsonResponse
from django.shortcuts import render

from multiplier.analysis.thesis_check import check_thesis
from multiplier.charting.ohlc import retrieve_daily_bars
from multiplier.data.news import CONFIG as NEWS, normalize_count
from multiplier.data.positions import get_position, get_positions
from multiplier.jobs.morning_run import last_run


def index(request):
	positions = get_positions()
	positions.sort(key=lambda position: position.symbol)
	context = {
		"as_of": last_run(),
		"positions": positions,
		"default_ticker": positions[0].symbol if positions else "SPY",
	}
	return render(request, "web/index.html", context)


def position_panel(request, ticker):
	"""HTMX target: re-renders the morning read / news panel for one ticker. `?count=` picks how many rows."""
	ticker = ticker.upper()
	count = normalize_count(request.GET.get("count"))
	try:
		check = check_thesis(ticker)
	except Exception:
		logging.exception(f'thesis check failed for {ticker}')
		check = None
	context = {
		"ticker": ticker,
		"position": get_position(ticker),
		"check": check,
		"verdicts": check.verdicts[:count] if check else [],
		"count": count,
		"count_options": NEWS.COUNT_OPTIONS,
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
