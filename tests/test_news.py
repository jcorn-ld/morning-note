import pytest

from multiplier.client.yfinance_client import NewsArticle
from multiplier.data import news
from multiplier.data.news import CONFIG, get_news, normalize_count
from multiplier.data.nyse_time import NYSETime


def test_stub_news_returns_count_articles_newest_first():
	articles = get_news("amzn", 10)
	assert len(articles) == 10
	assert all(isinstance(a, NewsArticle) for a in articles)
	assert all(isinstance(a.publish_time, NYSETime) for a in articles)
	assert len({a.id for a in articles}) == 10
	times = [a.publish_time for a in articles]
	assert times == sorted(times, reverse=True)
	assert "AMZN" in articles[0].title
	assert len(articles[0].text) > 200
	assert articles[0].link.startswith("https://")


def test_get_news_calls_client_when_stubs_off(monkeypatch):
	monkeypatch.delenv("MORNING_NOTE_STUBS")
	fake = [NewsArticle(id=str(n), publish_time=None, title=f"t{n}", text="", link="", local_path=None, mime_type=None) for n in range(7)]
	calls = []
	def fake_client(symbol, count):
		calls.append((symbol, count))
		return fake[:count]
	monkeypatch.setattr(news, "retrieve_news_for_symbol", fake_client)
	assert get_news("ge", 5) == fake[:5]
	assert calls == [("GE", 5)]


@pytest.mark.parametrize("value, expected", [
	(None, 5), ("", 5), ("5", 5), ("10", 10), ("20", 20), ("100", 100), ("7", 5), ("abc", 5), (100, 100),
])
def test_normalize_count(value, expected):
	assert normalize_count(value) == expected
	assert CONFIG.DEFAULT_COUNT in CONFIG.COUNT_OPTIONS


def test_empty_news_result_is_not_left_in_the_cache(monkeypatch):
	from multiplier.client.yfinance_client import news_cache, retrieve_news_for_symbol
	monkeypatch.delenv("MORNING_NOTE_STUBS")
	key = retrieve_news_for_symbol.__cache_key__("ZZTEST", 100)
	news_cache.set(key, [], expire=60)                       # what the memoize would have stored
	monkeypatch.setattr(news, "retrieve_news_for_symbol", retrieve_news_for_symbol)
	monkeypatch.setattr(news.retrieve_news_for_symbol, "__wrapped__", lambda symbol, count=100: [], raising=False)
	assert get_news("ZZTEST", 100) == []
	assert news_cache.get(key) is None
