from multiplier.analysis.thesis_check import CONFIG, ThesisCheck, check_cache, check_thesis, excerpt
from multiplier.client.yfinance_client import NewsArticle


def test_check_thesis_zips_articles_with_scores():
	check = check_thesis("amzn", 5)
	assert isinstance(check, ThesisCheck)
	assert check.symbol == "AMZN" and check.count == 5
	assert check.thesis is not None and check.thesis.symbol == "AMZN"
	assert len(check.verdicts) == 5
	for verdict in check.verdicts:
		assert isinstance(verdict.article, NewsArticle)
		assert 0 <= verdict.score <= 1
		assert verdict.rationale
		assert len(verdict.excerpt) <= CONFIG.EXCERPT_CHARS
		assert verdict.article.text.startswith(verdict.excerpt)
	assert 0 <= check.score <= 1
	assert check.overall_read


def test_check_thesis_without_thesis_keeps_news_unscored():
	check = check_thesis("SPY", 5)
	assert check.thesis is None
	assert len(check.verdicts) == 5
	assert all(verdict.score is None for verdict in check.verdicts)
	assert check.score is None
	assert check.overall_read == ''


def test_assessment_failure_keeps_news_unscored(monkeypatch):
	def boom(thesis_body, articles):
		raise RuntimeError("openai down")
	monkeypatch.setattr("multiplier.analysis.thesis_check.assess_thesis", boom)
	check = check_thesis("AMZN", 5)
	assert check.thesis is not None
	assert len(check.verdicts) == 5
	assert all(verdict.score is None for verdict in check.verdicts)
	assert check.score is None


def test_stub_checks_never_enter_the_cache():
	before = len(check_cache)
	check_thesis("GE", 5)
	assert len(check_cache) == before


def test_excerpt_cuts_on_word_boundary():
	assert excerpt("short text") == "short text"
	assert excerpt(None) == ""
	assert excerpt("alpha beta, gamma delta", 12) == "alpha beta"
