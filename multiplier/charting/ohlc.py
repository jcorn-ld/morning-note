import logging
import math

from multiplier.client.yfinance_client import StockTick, retrieve_history_for_dt
from multiplier.data.nyse_time import NYSETime


class CONFIG:
	LOOKBACK_YEARS = 1
	INTERVAL = 'day'

def retrieve_daily_bars(symbol:str) -> [dict]:
	"""One year of daily candles for `symbol`, in the Lightweight Charts data contract."""
	logging.debug(f'retrieving daily bars for {symbol}')
	now = NYSETime.now()
	end_date = NYSETime(now.year, now.month, now.day)
	start_date = end_date.plus_delta(years=-CONFIG.LOOKBACK_YEARS)
	ticks = retrieve_history_for_dt(symbol, start_date, end_date, CONFIG.INTERVAL)
	return to_lightweight(ticks)

def to_lightweight(ticks:[StockTick]) -> [dict]:
	"""
	StockTick -> {"time": "YYYY-MM-DD", "open", "high", "low", "close", "volume"},
	sorted ascending by time, with incomplete bars dropped.
	"""
	bars = []
	for tick in sorted(ticks, key=lambda t: t.timestamp):
		values = (tick.open, tick.high, tick.low, tick.close)
		if any(v is None or math.isnan(v) for v in values):
			continue
		bar = {
			'time': tick.timestamp.strftime('%Y-%m-%d'),
			'open': float(tick.open),
			'high': float(tick.high),
			'low': float(tick.low),
			'close': float(tick.close),
			'volume': int(tick.volume) if tick.volume is not None and not math.isnan(tick.volume) else 0
		}
		bars.append(bar)

	return bars
