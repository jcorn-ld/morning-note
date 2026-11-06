import pytest

from multiplier.data.nyse_time import NYSETime
from multiplier.jobs import morning_run
from multiplier.jobs.morning_run import CONFIG, last_run, run_cache, run_morning


@pytest.fixture(autouse=True)
def keep_real_run_state():
	"""Tests must not leave a fake 'last run' in the real cache, or the page header would show it."""
	previous = run_cache.get(CONFIG.LAST_RUN_KEY)
	run_cache.delete(CONFIG.LOCK_KEY)
	yield
	run_cache.delete(CONFIG.LOCK_KEY)
	if previous is None:
		run_cache.delete(CONFIG.LAST_RUN_KEY)
	else:
		run_cache.set(CONFIG.LAST_RUN_KEY, previous, expire=CONFIG.LAST_RUN_EXPIRY_SECONDS)


def test_run_morning_warms_every_symbol_and_stamps_the_time(monkeypatch):
	warmed = []
	monkeypatch.setattr(morning_run, "retrieve_daily_bars", lambda symbol: warmed.append(symbol))

	finished = run_morning()

	assert isinstance(finished, NYSETime)
	assert sorted(warmed) == sorted(p.symbol for p in morning_run.get_positions())
	assert last_run() == finished
	assert run_cache.get(CONFIG.LOCK_KEY) is None


def test_run_morning_continues_past_a_failing_symbol(monkeypatch):
	def flaky(symbol):
		if symbol == "GE":
			raise RuntimeError("yahoo down")
	monkeypatch.setattr(morning_run, "retrieve_daily_bars", flaky)
	assert isinstance(run_morning(), NYSETime)


def test_run_morning_skips_when_locked(monkeypatch):
	monkeypatch.setattr(morning_run, "retrieve_daily_bars", lambda symbol: None)
	run_cache.set(CONFIG.LOCK_KEY, True, expire=60)
	assert run_morning() is None
