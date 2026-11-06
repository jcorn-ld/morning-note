import json
import logging
from dataclasses import dataclass

import diskcache
import openai

from multiplier.client.stubs import CONFIG as STUBS, stubs_enabled
from multiplier.client.yfinance_client import NewsArticle
from multiplier.data.nyse_time import NYSETime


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
	MODEL = 'gpt-5.5'
	REASONING_EFFORT = 'medium'
	ARTICLE_TEXT_CHARS = 1500
	TIMEOUT_SECONDS = 180
	MAX_RETRIES = 2
	ASSESSMENT_EXPIRY_SECONDS = 36 * 3600
	BRIEF_DAY_START_HOUR = 6     # the brief day rolls at 06:00 ET so the 06:30 run computes a fresh read
	STUB_SCORES = (0.82, 0.37, 0.61, 0.45, 0.93, 0.28, 0.55, 0.49)
	STUB_SCORE = 0.63
	STUB_RATIONALE_CHARS = 120
	STUB_OVERALL_READ_CHARS = 440

RESPONSE_SCHEMA = {
	'type': 'object',
	'properties': {
		'articles': {
			'type': 'array',
			'items': {
				'type': 'object',
				'properties': {
					'id': {'type': 'string'},
					'score': {'type': 'number'},
					'rationale': {'type': 'string'},
				},
				'required': ['id', 'score', 'rationale'],
				'additionalProperties': False,
			},
		},
		'overall': {
			'type': 'object',
			'properties': {
				'score': {'type': 'number'},
				'read': {'type': 'string'},
			},
			'required': ['score', 'read'],
			'additionalProperties': False,
		},
	},
	'required': ['articles', 'overall'],
	'additionalProperties': False,
}

INTRO = (
	'You are the portfolio manager who wrote the investment thesis below. Read it as your own: its key drivers, '
	'what would break it, and the upcoming catalysts. Today is {today} ET.\n'
	'\n'
	'=== THESIS ===\n'
	'{thesis_body}\n'
	'=== END THESIS ===\n'
)

ARTICLES_INSTRUCTION = (
	'\n'
	'Below are {count} recent news articles returned by a search for {symbol}, each labelled with a short id such as n1. '
	'Some may not concern the company at all. '
	'For each article, judge whether its content supports your thesis on a scale from 0 to 1, where 1 means strongly '
	'supports, 0 means strongly undermines, and an article with no bearing on the thesis scores 0.5. Give a one- or '
	'two-sentence rationale that cites the specific driver, risk, or catalyst the article touches.\n'
)

ARTICLE = (
	'\n'
	'--- ARTICLE id={id} ---\n'
	'Published: {published} ET\n'
	'Title: {title}\n'
	'{text}\n'
)

OUTPUT_INSTRUCTION = (
	'\n'
	'Return a JSON object with two keys. "articles": a list with one entry per article above, each holding "id" '
	'(copied exactly), "score" (a number from 0 to 1) and "rationale" (a string). "overall": an object holding "score" '
	"(a number from 0 to 1, your net view of whether this morning's news supports the thesis) and \"read\" (three to five "
	'sentences: what the news means for the thesis and what to watch today). '
	'Do not include anything other than the raw JSON in your response. Ensure that the JSON is properly formatted. '
	'Use “” to surround any direct quotes excerpted from an article.'
)

def assess_thesis(symbol:str, thesis_body:str, articles:[NewsArticle]) -> ThesisAssessment:
	"""One call per symbol: scores every article against the thesis and returns an overall verdict."""
	logging.debug(f'assessing {len(articles)} articles against the {symbol} thesis ({len(thesis_body)} chars)')
	if stubs_enabled():
		return stub_assess_thesis(articles)
	# One model call per symbol per brief day. Keyed by hand rather than memoized because the key must
	# exclude the articles: news refreshes every few minutes and must not trigger a new call.
	key = (symbol, brief_date())
	cached = assessment_cache.get(key)
	if cached is not None:
		return cached
	prompt = build_prompt(symbol, thesis_body, articles)
	assessment = parse_assessment(request_assessment(prompt), prompt_keys(articles))
	assessment_cache.set(key, assessment, expire=CONFIG.ASSESSMENT_EXPIRY_SECONDS)
	return assessment

def brief_date(now:NYSETime | None = None) -> str:
	"""ISO date of the brief day, which starts at BRIEF_DAY_START_HOUR ET rather than midnight."""
	now = now or NYSETime.now()
	return now.plus_delta(hours=-CONFIG.BRIEF_DAY_START_HOUR).strftime('%Y-%m-%d')

def prompt_keys(articles:[NewsArticle]) -> dict:
	"""Short per-prompt key (n1, n2, ...) -> article id. The model copies these reliably; the hash ids stay out of the prompt."""
	return {f'n{n + 1}': article.id for n, article in enumerate(articles)}

def build_prompt(symbol:str, thesis_body:str, articles:[NewsArticle], today:NYSETime | None = None) -> str:
	today = today or NYSETime.now()
	parts = [INTRO.format(today=today.strftime('%A %d %B %Y'), thesis_body=thesis_body.strip())]
	parts.append(ARTICLES_INSTRUCTION.format(count=len(articles), symbol=symbol))
	for key, article in zip(prompt_keys(articles), articles):
		published = article.publish_time.strftime('%Y-%m-%d %H:%M') if article.publish_time else 'unknown'
		parts.append(ARTICLE.format(
			id = key,
			published = published,
			title = (article.title or '').strip(),
			text = (article.text or '').strip()[:CONFIG.ARTICLE_TEXT_CHARS]
		))
	parts.append(OUTPUT_INSTRUCTION)
	return ''.join(parts)

assessment_cache = diskcache.Cache(directory ='_cache/openai/assessment')

def request_assessment(prompt:str) -> str:
	"""Sends the prompt and returns the model's raw JSON text."""
	logging.debug(f'requesting assessment from {CONFIG.MODEL} ({len(prompt)} chars)')
	client = openai.OpenAI(timeout=CONFIG.TIMEOUT_SECONDS, max_retries=CONFIG.MAX_RETRIES)
	response = client.responses.create(
		model = CONFIG.MODEL,
		reasoning = {'effort': CONFIG.REASONING_EFFORT},
		input = prompt,
		text = {'format': {'type': 'json_schema', 'name': 'thesis_assessment', 'strict': True, 'schema': RESPONSE_SCHEMA}},
	)
	usage = response.usage
	logging.info(f'{CONFIG.MODEL} usage: input={usage.input_tokens} output={usage.output_tokens} total={usage.total_tokens}')
	return response.output_text

def parse_assessment(reply:str, keys:dict) -> ThesisAssessment:
	"""
	Raw JSON text -> ThesisAssessment. Entries are matched to articles by the prompt key, never by position;
	scores are clamped to 0..1 and entries whose key cannot be resolved are dropped.
	"""
	data = json.loads(reply)
	assessments = []
	for entry in data['articles']:
		article_id = resolve_key(entry['id'], keys)
		if article_id is None:
			logging.warning(f'assessment for unknown article key {entry["id"]} dropped')
			continue
		assessments.append(ArticleAssessment(
			article_id = article_id,
			score = clamp_score(entry['score']),
			rationale = str(entry.get('rationale', '')).strip()
		))
	overall = data['overall']
	return ThesisAssessment(articles=assessments, score=clamp_score(overall['score']), overall_read=str(overall['read']).strip())

def resolve_key(key, keys:dict) -> str | None:
	"""Exact key, else the one known key the returned key extends or truncates by a single character (a copy slip)."""
	key = str(key).strip()
	if key in keys:
		return keys[key]
	candidates = [known for known in keys if known == key[:-1] or known[:-1] == key]
	return keys[candidates[0]] if len(candidates) == 1 else None

def clamp_score(value) -> float:
	return min(1.0, max(0.0, float(value)))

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
