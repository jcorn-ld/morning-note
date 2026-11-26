import logging
from dataclasses import dataclass

from multiplier.analysis.assessment import assess_thesis
from multiplier.client.yfinance_client import NewsArticle
from multiplier.data.news import get_news
from multiplier.data.theses import Thesis, get_thesis


@dataclass
class ArticleVerdict:
	article: NewsArticle
	excerpt: str
	score: float | None      # None when there was no thesis to score against, or the assessment failed
	rationale: str

@dataclass
class ThesisCheck:
	symbol: str
	thesis: Thesis | None
	verdicts: [ArticleVerdict]
	score: float | None
	overall_read: str

class CONFIG:
	EXCERPT_CHARS = 200

def check_thesis(symbol:str) -> ThesisCheck:
	"""
	The one object the position panel renders: thesis, latest news, and the per-article and overall verdicts.
	Pure assembly; every network call underneath (news, thesis file, the model) carries its own cache.
	"""
	symbol = symbol.strip().upper()
	logging.debug(f'checking thesis for {symbol}')
	thesis = get_thesis(symbol)
	articles = get_news(symbol)
	if thesis is None or not articles:
		return ThesisCheck(symbol, thesis, unscored(articles), None, '')

	try:
		assessment = assess_thesis(symbol, thesis.body, articles)
	except Exception:
		logging.exception(f'assessment failed for {symbol}; showing news unscored')
		return ThesisCheck(symbol, thesis, unscored(articles), None, '')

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
	return ThesisCheck(symbol, thesis, verdicts, assessment.score, assessment.overall_read)

def unscored(articles:[NewsArticle]) -> [ArticleVerdict]:
	return [ArticleVerdict(article, excerpt(article.text), None, '') for article in articles]

def excerpt(text:str | None, limit:int = CONFIG.EXCERPT_CHARS) -> str:
	"""First `limit` characters of `text`, cut back to a word boundary."""
	text = (text or '').strip()
	if len(text) <= limit:
		return text
	return text[:limit].rsplit(' ', 1)[0].rstrip(' ,;:.')
