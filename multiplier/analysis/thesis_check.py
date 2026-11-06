import logging
from dataclasses import dataclass

import diskcache

from multiplier.client.openai_client import assess_thesis
from multiplier.client.stubs import stubs_enabled
from multiplier.client.yfinance_client import NewsArticle
from multiplier.data.news import get_news
from multiplier.data.theses import Thesis, get_thesis


@dataclass
class ArticleVerdict:
	article: NewsArticle
	excerpt: str
	score: float | None      # None when there was no thesis to score against
	rationale: str

@dataclass
class ThesisCheck:
	symbol: str
	count: int
	thesis: Thesis | None
	verdicts: [ArticleVerdict]
	score: float | None
	overall_read: str

class CONFIG:
	CHECK_EXPIRY_SECONDS = 3600
	EXCERPT_CHARS = 200

def check_thesis(symbol:str, count:int) -> ThesisCheck:
	"""The one object the position panel renders: thesis, latest news, and the per-article and overall verdicts."""
	symbol = symbol.strip().upper()
	if stubs_enabled():
		return build_thesis_check(symbol, count)    # lorem ipsum never enters the cache
	return cached_thesis_check(symbol, count)

check_cache = diskcache.Cache(directory ='_cache/thesis_check')
@check_cache.memoize(name='check_cache', expire=CONFIG.CHECK_EXPIRY_SECONDS)
def cached_thesis_check(symbol:str, count:int) -> ThesisCheck:
	return build_thesis_check(symbol, count)

def build_thesis_check(symbol:str, count:int) -> ThesisCheck:
	logging.debug(f'checking thesis for {symbol} against {count} articles')
	thesis = get_thesis(symbol)
	articles = get_news(symbol, count)
	if thesis is None or not articles:
		verdicts = [ArticleVerdict(article, excerpt(article.text), None, '') for article in articles]
		return ThesisCheck(symbol, count, thesis, verdicts, None, '')

	try:
		assessment = assess_thesis(thesis.body, articles)
	except Exception:
		logging.exception(f'assessment failed for {symbol}; showing news unscored')
		verdicts = [ArticleVerdict(article, excerpt(article.text), None, '') for article in articles]
		return ThesisCheck(symbol, count, thesis, verdicts, None, '')
	scored = {a.article_id: a for a in assessment.articles}
	verdicts = []
	for article in articles:
		assessed = scored.get(article.id)
		verdicts.append(ArticleVerdict(
			article = article,
			excerpt = excerpt(article.text),
			score = assessed.score if assessed else None,
			rationale = assessed.rationale if assessed else ''
		))
	return ThesisCheck(symbol, count, thesis, verdicts, assessment.score, assessment.overall_read)

def excerpt(text:str | None, limit:int = CONFIG.EXCERPT_CHARS) -> str:
	"""First `limit` characters of `text`, cut back to a word boundary."""
	text = (text or '').strip()
	if len(text) <= limit:
		return text
	return text[:limit].rsplit(' ', 1)[0].rstrip(' ,;:.')
