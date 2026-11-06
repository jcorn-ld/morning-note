import pytest

from multiplier.data.nyse_time import NYSETime
from multiplier.data.positions import TradePosition, get_positions


def test_get_positions_parses_every_row():
	positions = get_positions.__wrapped__()  # bypass the diskcache layer
	assert len(positions) == 20
	assert all(isinstance(p, TradePosition) for p in positions)
	assert {p.side for p in positions} == {"long", "short"}


def test_get_positions_types():
	nvda = next(p for p in get_positions.__wrapped__() if p.symbol == "NVDA")
	assert nvda.company == "NVIDIA Corporation"
	assert nvda.side == "long"
	assert isinstance(nvda.shares, int) and nvda.shares == 279000
	assert isinstance(nvda.entry_date, NYSETime) and nvda.entry_date == NYSETime(2026, 8, 28)
	assert nvda.entry_price == pytest.approx(217.55)
	assert nvda.pct_of_nav == pytest.approx(9.5)


def test_get_positions_is_cached():
	first = get_positions()
	second = get_positions()
	assert first == second
	assert first is not second  # each call returns its own unpickled list, safe to sort in place


@pytest.mark.django_db
def test_index_lists_positions_alphabetized(client):
	response = client.get("/")
	assert response.status_code == 200
	html = response.content.decode()
	symbols = sorted(p.symbol for p in get_positions())
	assert symbols[0] == "AMZN"
	last = -1
	for symbol in symbols:
		idx = html.index(f'data-ticker="{symbol}"')
		assert idx > last
		last = idx
	assert 'class="table__row is-active" data-ticker="AMZN"' in html
	assert 'id="chart" class="chart" data-ticker="AMZN"' in html
