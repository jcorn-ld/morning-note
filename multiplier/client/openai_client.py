import logging
from dataclasses import dataclass

from multiplier.client.stubs import CONFIG as STUBS, stubs_enabled
from multiplier.client.yfinance_client import NewsArticle


@dataclass
class ArticleAssessment:
	article_id: str
	score: float        # 0..1; above 0.5 the article supports the thesis
	rationale: str

@dataclass
class ThesisAssessment:
	articles: [ArticleAssessment]
	score: float        # 0..1; net support for the thesis across the articles
	overall_read: str   # the morning read: a few sentences on what the news means for the thesis

class CONFIG:
	MODEL = 'gpt-4o-mini'    # TODO step 3: confirm model, prompt and response fields
	STUB_SCORES = (0.82, 0.37, 0.61, 0.45, 0.93, 0.28, 0.55, 0.49)
	STUB_SCORE = 0.63
	STUB_RATIONALE_CHARS = 120
	STUB_OVERALL_READ_CHARS = 440

def assess_thesis(thesis_body:str, articles:[NewsArticle]) -> ThesisAssessment:
	"""One call per symbol: scores every article against the thesis and returns an overall verdict."""
	logging.debug(f'assessing {len(articles)} articles against a {len(thesis_body)} char thesis')
	if stubs_enabled():
		return stub_assess_thesis(articles)
	# TODO step 3: build the prompt from thesis_body and the articles, call OpenAI in JSON mode, parse the reply.
	raise NotImplementedError(f'OpenAI call is not wired yet; set {STUBS.STUBS_ENV_VAR}=1')

def stub_assess_thesis(articles:[NewsArticle]) -> ThesisAssessment:
	assessments = []
	for n, article in enumerate(articles):
		assessments.append(ArticleAssessment(
			article_id = article.id,
			score = CONFIG.STUB_SCORES[n % len(CONFIG.STUB_SCORES)],
			rationale = STUBS.LOREM[:CONFIG.STUB_RATIONALE_CHARS]
		))
	return ThesisAssessment(
		articles = assessments,
		score = CONFIG.STUB_SCORE,
		overall_read = STUBS.LOREM[:CONFIG.STUB_OVERALL_READ_CHARS]
	)
