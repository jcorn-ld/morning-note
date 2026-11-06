import hashlib
import logging
from dataclasses import dataclass

import diskcache
import yfinance

from multiplier.data.nyse_time import NYSETime
from newspaper import Article


@dataclass
class NewsArticle:
	id: str
	publish_time: NYSETime | None
	title: str | None
	text: str | None
	link: str
	local_path: str | None
	mime_type: str | None

@dataclass
class StockTick:
	symbol: str
	open: float
	close: float
	high: float
	low: float
	vwap: float|None
	volume: int
	timestamp: NYSETime
	data_source: str

class CONFIG:
	HISTORY_EXPIRY_SECONDS = 540
	NEWS_CACHE_EXPIRY_SECONDS = 540
	ARTICLE_EXPIRY_SECONDS = 7 * 24 * 3600
	NEWS_COUNT = 100

history_cache = diskcache.Cache(directory ='_cache/yfinance/history')
@history_cache.memoize(name='history_cache', expire=CONFIG.HISTORY_EXPIRY_SECONDS)
def retrieve_history_for_dt(symbol:str, start_date:NYSETime, end_date:NYSETime, interval:str)->[StockTick]:
	logging.debug(f'retrieving history')
	if start_date < NYSETime.now().plus_delta(weeks=-2) and interval == 'minute':
		raise Exception('start_date cannot be greater than 2wk ago')
	use_symbol = symbol
	if symbol == 'SPX':
		use_symbol = '^SPX'
	if symbol == 'ES1':
		use_symbol = 'ES=F'

	ticker = yfinance.Ticker(use_symbol)
	yfinance_interval = '1m'
	if interval == 'day':
		yfinance_interval = '1d'
		end_date = end_date.plus_delta(days=1)
	elif interval == 'minute':
		end_date = end_date.plus_delta(minutes=1)
	hist = ticker.history(start=start_date, end=end_date, interval=yfinance_interval, prepost=True)

	result = []
	for timestamp, row in hist.iterrows():
		stock_tick = StockTick(
			symbol=symbol,
			open = row['Open'],
			close = row['Close'],
			high = row['High'],
			low = row['Low'],
			volume = row['Volume'],
			vwap = None,
			timestamp = NYSETime.from_timestamp(timestamp.timestamp() * 1000),
			data_source = 'YFINANCE'
		)
		result.append(stock_tick)

	return result

news_cache = diskcache.Cache(directory ='_cache/yfinance/news')
@news_cache.memoize(name='news_cache', expire=CONFIG.NEWS_CACHE_EXPIRY_SECONDS)
def retrieve_news_for_symbol(symbol, count=CONFIG.NEWS_COUNT) -> [NewsArticle]:
	logging.debug(f'Fetching {count} articles for {symbol}')
	results = yfinance.Search(symbol, news_count=count)
	news_articles = []

	for i in results.news:
		article_link = i['link']
		title, text = download_article(article_link, i.get('title'))

		news_article = NewsArticle(
			id = article_id(article_link),
			publish_time = NYSETime.from_timestamp(i['providerPublishTime']*1000),
			title = title,
			text = text,
			link = i['link'],
			local_path = None,
			mime_type = None
		)

		news_articles.append(news_article)

	return news_articles

def article_id(link:str) -> str:
	"""Stable id for an article: the same link always yields the same id, so downstream caches keyed on ids survive a refetch."""
	return hashlib.sha1(link.encode('utf-8')).hexdigest()[:16]

article_cache = diskcache.Cache(directory ='_cache/yfinance/articles')
@article_cache.memoize(name='article_cache', expire=CONFIG.ARTICLE_EXPIRY_SECONDS)
def parse_article(link) -> (str, str):
	"""Title and full text via newspaper. Cached per link since a body never changes; a failure raises so it is retried."""
	article = Article(link)
	article.download()
	article.parse()
	return article.title, article.text

def download_article(link, fallback_title) -> (str, str):
	"""Full text via newspaper; a failed download keeps the search-result title with empty text."""
	try:
		title, text = parse_article(link)
		return title or fallback_title, text
	except Exception:
		logging.warning(f'could not download article {link}', exc_info=True)
		return fallback_title, ''