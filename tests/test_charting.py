import math

from multiplier.charting.ohlc import to_lightweight
from multiplier.client.yfinance_client import StockTick
from multiplier.data.nyse_time import NYSETime


def _tick(day, open_=10.0, high=11.0, low=9.0, close=10.5, volume=1000.0):
	return StockTick(
		symbol="TEST", open=open_, close=close, high=high, low=low, vwap=None,
		volume=volume, timestamp=NYSETime(2026, 11, day), data_source="TEST",
	)


def test_to_lightweight_contract():
	bars = to_lightweight([_tick(3), _tick(2)])
	assert [b["time"] for b in bars] == ["2026-11-02", "2026-11-03"]
	bar = bars[0]
	assert set(bar) == {"time", "open", "high", "low", "close", "volume"}
	assert all(type(bar[k]) is float for k in ("open", "high", "low", "close"))
	assert type(bar["volume"]) is int and bar["volume"] == 1000


def test_to_lightweight_drops_incomplete_bars():
	bars = to_lightweight([_tick(2), _tick(3, close=math.nan), _tick(4, volume=math.nan)])
	assert [b["time"] for b in bars] == ["2026-11-02", "2026-11-04"]
	assert bars[1]["volume"] == 0


def test_to_lightweight_empty():
	assert to_lightweight([]) == []
