import logging

from multiplier.client.stubs import CONFIG as STUBS, stubs_enabled
from multiplier.client.yfinance_client import NewsArticle, news_cache, retrieve_news_for_symbol
from multiplier.data.nyse_time import NYSETime


class CONFIG:
	DEFAULT_COUNT = 5            # rows shown by default; the view slices
	COUNT_OPTIONS = (5, 10, 20, 100)
	FETCH_COUNT = 100            # always fetched and always scored, so the dropdown is a free re-render
	STUB_HOURS_BETWEEN_ARTICLES = 3
	STUB_LINK = 'https://example.com/{symbol}/lorem-ipsum-{n}'

def get_news(symbol:str, count:int = CONFIG.FETCH_COUNT) -> [NewsArticle]:
	"""Newest `count` articles for `symbol`. Caching lives in the client."""
	logging.debug(f'getting {count} articles for {symbol}')
	symbol = symbol.strip().upper()
	if stubs_enabled():
		return stub_news(symbol, count)
	articles = retrieve_news_for_symbol(symbol, count)
	if not articles:
		# An empty result is usually Yahoo throttling, not an absence of news: do not let it sit in the cache.
		news_cache.delete(retrieve_news_for_symbol.__cache_key__(symbol, count))
	return articles

def stub_news(symbol:str, count:int) -> [NewsArticle]:
	now = NYSETime.now()
	articles = []
	for n in range(count):
		articles.append(NewsArticle(
			id = f'stub-{symbol}-{n}',
			publish_time = now.plus_delta(hours=-n * CONFIG.STUB_HOURS_BETWEEN_ARTICLES),
			title = f'Lorem ipsum {n + 1}: {symbol} dolor sit amet consectetur adipiscing',
			text = STUBS.LOREM,
			link = CONFIG.STUB_LINK.format(symbol=symbol, n=n),
			local_path = None,
			mime_type = None
		))
	return articles

def normalize_count(value) -> int:
	"""Coerce a request value to one of COUNT_OPTIONS, falling back to DEFAULT_COUNT."""
	try:
		count = int(value)
	except (TypeError, ValueError):
		return CONFIG.DEFAULT_COUNT
	return count if count in CONFIG.COUNT_OPTIONS else CONFIG.DEFAULT_COUNT
