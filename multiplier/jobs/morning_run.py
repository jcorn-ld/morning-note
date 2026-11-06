import concurrent.futures
import logging

import diskcache

from multiplier.analysis.thesis_check import check_thesis
from multiplier.charting.ohlc import retrieve_daily_bars
from multiplier.data.nyse_time import NYSETime
from multiplier.data.positions import get_positions


class CONFIG:
	WORKERS = 4
	SYMBOL_TIMEOUT_SECONDS = 300
	LOCK_KEY = 'running'
	LOCK_EXPIRY_SECONDS = 600         # a hung run releases the lock after this; the next cycle proceeds
	LAST_RUN_KEY = 'last_run'
	LAST_RUN_EXPIRY_SECONDS = 36 * 3600

run_cache = diskcache.Cache(directory ='_cache/morning_run')

def run_morning() -> NYSETime | None:
	"""
	Warms every cache the dashboard reads (prices, news, theses, AI reads) for every position and
	records the finish time. Returns that time, or None when another run holds the lock.
	"""
	if not run_cache.add(CONFIG.LOCK_KEY, True, expire=CONFIG.LOCK_EXPIRY_SECONDS):
		logging.warning('morning run skipped: another run is in progress')
		return None
	try:
		symbols = [position.symbol for position in get_positions()]
		logging.info(f'morning run: warming {len(symbols)} symbols')
		pool = concurrent.futures.ThreadPoolExecutor(max_workers=CONFIG.WORKERS)
		futures = {pool.submit(warm_symbol, symbol): symbol for symbol in symbols}
		for future, symbol in futures.items():
			try:
				future.result(timeout=CONFIG.SYMBOL_TIMEOUT_SECONDS)
			except Exception:
				logging.exception(f'morning run: {symbol} failed or timed out; continuing')
		pool.shutdown(wait=False)   # a stuck symbol must not hold the run open
		finished = NYSETime.now()
		run_cache.set(CONFIG.LAST_RUN_KEY, finished, expire=CONFIG.LAST_RUN_EXPIRY_SECONDS)
		logging.info(f'morning run: finished at {finished}')
		return finished
	finally:
		run_cache.delete(CONFIG.LOCK_KEY)

def warm_symbol(symbol:str):
	"""The exact calls the page makes for one ticker, so the caches they fill are the ones the view reads."""
	retrieve_daily_bars(symbol)
	check_thesis(symbol)

def last_run() -> NYSETime | None:
	"""Finish time of the latest run, read from the cache without running anything."""
	return run_cache.get(CONFIG.LAST_RUN_KEY)
