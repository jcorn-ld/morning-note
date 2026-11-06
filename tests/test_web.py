import pytest


def test_index_renders(client):
	response = client.get("/")
	assert response.status_code == 200
	assert b"Positions" in response.content


def test_ohlc_json_contract(client, monkeypatch):
	bars = [{"time": "2026-11-05", "open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5, "volume": 10}]
	monkeypatch.setattr("web.views.retrieve_daily_bars", lambda symbol: bars if symbol == "SPY" else [])
	response = client.get("/api/ohlc/spy/")
	assert response.status_code == 200
	assert response.json() == bars


def test_ohlc_json_fails_soft(client, monkeypatch):
	def boom(symbol):
		raise RuntimeError("upstream down")
	monkeypatch.setattr("web.views.retrieve_daily_bars", boom)
	response = client.get("/api/ohlc/spy/")
	assert response.status_code == 200
	assert response.json() == []


def test_position_panel_partial(client):
	response = client.get("/panel/spy/")
	assert response.status_code == 200
	assert b"SPY" in response.content


def test_position_panel_shows_company_news_and_verdicts(client):
	from html import unescape
	html = unescape(client.get("/panel/amzn/").content.decode())
	assert "Amazon.com, Inc." in html
	assert 'id="article-count"' in html
	assert '<option value="5" selected>' in html
	assert html.count('class="news__item"') == 5
	assert "SUPPORTS THESIS — 82%" in html
	assert "DOESN'T SUPPORT THESIS — 63%" in html
	assert "(read more)" in html
	assert 'class="ai"' in html
	assert "SUPPORTS THESIS — 63%" in html
	assert html.count('class="ai ai--article"') == 5
	assert ">Thesis<" not in html
	assert "Thesis not loaded" not in html


def test_position_panel_count_param(client):
	assert client.get("/panel/amzn/?count=100").content.decode().count('class="news__item"') == 100
	html = client.get("/panel/amzn/?count=7").content.decode()
	assert html.count('class="news__item"') == 5
	assert '<option value="5" selected>' in html


def test_position_panel_fails_soft(client, monkeypatch):
	def boom(symbol):
		raise RuntimeError("upstream down")
	monkeypatch.setattr("web.views.check_thesis", boom)
	response = client.get("/panel/amzn/")
	assert response.status_code == 200
	assert b"News unavailable" in response.content
	assert b"Amazon.com, Inc." in response.content


def test_index_header_shows_last_run(client, monkeypatch):
	from multiplier.data.nyse_time import NYSETime
	monkeypatch.setattr("web.views.last_run", lambda: NYSETime(2026, 11, 6, 7, 25))
	html = client.get("/").content.decode()
	assert "Report as of Fri 6 Nov, 07:25 ET" in html


def test_index_header_without_a_run(client, monkeypatch):
	monkeypatch.setattr("web.views.last_run", lambda: None)
	html = client.get("/").content.decode()
	assert "Report as of" not in html
