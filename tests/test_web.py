import pytest


@pytest.mark.django_db
def test_index_renders(client):
	response = client.get("/")
	assert response.status_code == 200
	assert b"Positions" in response.content


@pytest.mark.django_db
def test_ohlc_json_contract(client, monkeypatch):
	bars = [{"time": "2026-11-05", "open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5, "volume": 10}]
	monkeypatch.setattr("web.views.retrieve_daily_bars", lambda symbol: bars if symbol == "SPY" else [])
	response = client.get("/api/ohlc/spy/")
	assert response.status_code == 200
	assert response.json() == bars


@pytest.mark.django_db
def test_ohlc_json_fails_soft(client, monkeypatch):
	def boom(symbol):
		raise RuntimeError("upstream down")
	monkeypatch.setattr("web.views.retrieve_daily_bars", boom)
	response = client.get("/api/ohlc/spy/")
	assert response.status_code == 200
	assert response.json() == []


@pytest.mark.django_db
def test_position_panel_partial(client):
	response = client.get("/panel/spy/")
	assert response.status_code == 200
	assert b"SPY" in response.content
