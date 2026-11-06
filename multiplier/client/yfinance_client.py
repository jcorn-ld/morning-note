import logging
import secrets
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
	HISTORY_EXPIRY_SECONDS = 600
	NEWS_CACHE_EXPIRY_SECONDS = 300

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
def retrieve_news_for_symbol(symbol) -> [NewsArticle]:
	logging.debug(f'Fetching articles for {symbol}')
	results = yfinance.Search(symbol, news_count=100)
	news_articles = []

	for i in results.news:
		article_link = i['link']
		article = Article(article_link)
		article.download()
		article.parse()

		news_article = NewsArticle(
			id = secrets.token_hex(8),
			publish_time = i['providerPublishTime']*1000,
			title = article.title,
			text = article.text,
			link = i['link'],
			local_path = None,
			mime_type = None
		)

		news_articles.append(news_article)

	return news_articles