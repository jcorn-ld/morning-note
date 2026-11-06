import csv
import logging
from dataclasses import dataclass
from pathlib import Path

import diskcache

from multiplier.data.nyse_time import NYSETime


@dataclass
class TradePosition:
	symbol: str
	company: str
	side: str
	shares: int
	entry_date: NYSETime
	entry_price: float
	pct_of_nav: float

class CONFIG:
	POSITIONS_EXPIRY_SECONDS = 540
	POSITIONS_CSV_PATH = Path(__file__).resolve().parents[2] / 'assets' / 'positions.csv'

positions_cache = diskcache.Cache(directory ='_cache/positions')
@positions_cache.memoize(name='positions_cache', expire=CONFIG.POSITIONS_EXPIRY_SECONDS)
def get_positions() -> [TradePosition]:
	logging.debug(f'reading positions from {CONFIG.POSITIONS_CSV_PATH}')
	result = []
	with open(CONFIG.POSITIONS_CSV_PATH, newline='', encoding='utf-8') as f:
		for row in csv.DictReader(f):
			entry_date = datetime_from_iso(row['entry_date'])
			trade_position = TradePosition(
				symbol = row['ticker'].strip().upper(),
				company = row['company'].strip(),
				side = row['side'].strip().lower(),
				shares = int(row['shares']),
				entry_date = entry_date,
				entry_price = float(row['entry_price']),
				pct_of_nav = float(row['pct_of_nav'])
			)
			result.append(trade_position)

	return result

def datetime_from_iso(value:str) -> NYSETime:
	year, month, day = (int(part) for part in value.strip().split('-'))
	return NYSETime(year, month, day)

def get_position(symbol:str) -> TradePosition | None:
	symbol = symbol.strip().upper()
	return next((p for p in get_positions() if p.symbol == symbol), None)
