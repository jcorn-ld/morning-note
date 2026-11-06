import pytest

from multiplier.client import yfinance_client
from multiplier.client.yfinance_client import NewsArticle, retrieve_news_for_symbol
from multiplier.data.nyse_time import NYSETime


class FakeSearch:
	calls = []

	def __init__(self, query, news_count):
		FakeSearch.calls.append((query, news_count))
		self.news = [
			{"title": "Yahoo title one", "link": "https://example.com/one", "providerPublishTime": 1793921247},
			{"title": "Yahoo title two", "link": "https://example.com/broken", "providerPublishTime": 1793919577},
		]


class FakeArticle:
	def __init__(self, link):
		self.link = link
		self.title = "Parsed title"
		self.text = "Parsed body text"

	def download(self):
		if "broken" in self.link:
			raise RuntimeError("download failed")

	def parse(self):
		pass


def test_client_passes_count_emits_nysetime_and_fails_soft(monkeypatch):
	FakeSearch.calls.clear()
	monkeypatch.setattr(yfinance_client.yfinance, "Search", FakeSearch)
	monkeypatch.setattr(yfinance_client, "Article", FakeArticle)

	articles = retrieve_news_for_symbol.__wrapped__("AMZN", 2)   # bypass diskcache

	assert FakeSearch.calls == [("AMZN", 2)]
	assert len(articles) == 2
	assert all(isinstance(a, NewsArticle) for a in articles)
	assert all(isinstance(a.publish_time, NYSETime) for a in articles)
	assert articles[0].publish_time == NYSETime.from_timestamp(1793921247 * 1000)
	assert articles[0].title == "Parsed title" and articles[0].text == "Parsed body text"
	assert articles[1].title == "Yahoo title two" and articles[1].text == ""
	assert len({a.id for a in articles}) == 2
