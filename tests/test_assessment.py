import json

import pytest

from multiplier.analysis.assessment import (
	CONFIG, RESPONSE_SCHEMA, ArticleAssessment, ThesisAssessment, assess_thesis, assessment_cache, build_prompt,
	parse_assessment, brief_date, cache_key, prompt_keys, resolve_key,
)
from multiplier.client import claude_client
from multiplier.data.news import stub_news
from multiplier.data.nyse_time import NYSETime


def canned_reply(articles, overall_score=0.7):
	return json.dumps({
		"articles": [{"id": f"n{n + 1}", "score": 0.2 + 0.1 * n, "rationale": f"because {n}"} for n, a in enumerate(articles)],
		"overall": {"score": overall_score, "read": "Net supportive. Watch the AWS print."},
	})


def test_stub_assessment_scores_every_article():
	articles = stub_news("NVDA", 10)
	before = len(assessment_cache)
	assessment = assess_thesis("NVDA", "thesis body", articles)
	assert isinstance(assessment, ThesisAssessment)
	assert all(isinstance(a, ArticleAssessment) for a in assessment.articles)
	assert [a.article_id for a in assessment.articles] == [a.id for a in articles]
	assert all(0 <= a.score <= 1 and a.rationale for a in assessment.articles)
	assert any(a.score > 0.5 for a in assessment.articles)
	assert any(a.score < 0.5 for a in assessment.articles)
	assert 0 <= assessment.score <= 1
	assert len(assessment.overall_read) > 200
	assert len(assessment_cache) == before   # lorem ipsum never enters the cache


def test_build_prompt_contains_thesis_articles_and_directives():
	articles = stub_news("AMZN", 3)
	articles[1].text = "x" * (CONFIG.ARTICLE_TEXT_CHARS + 500)
	prompt = build_prompt("AMZN", "  THESIS BODY HERE  ", articles, today=NYSETime(2026, 11, 6))
	assert "Today is Friday 06 November 2026 ET" in prompt
	assert "=== THESIS ===\nTHESIS BODY HERE\n=== END THESIS ===" in prompt
	assert "3 recent news articles returned by a search for AMZN" in prompt
	for n, article in enumerate(articles):
		assert f"--- ARTICLE id=n{n + 1} ---" in prompt
		assert f"Title: {article.title}" in prompt
		assert article.id not in prompt
	assert prompt_keys(articles) == {"n1": articles[0].id, "n2": articles[1].id, "n3": articles[2].id}
	assert "x" * CONFIG.ARTICLE_TEXT_CHARS in prompt
	assert "x" * (CONFIG.ARTICLE_TEXT_CHARS + 1) not in prompt
	assert "Do not include anything other than the raw JSON in your response." in prompt
	assert "Use \u201c\u201d to surround any direct quotes excerpted from an article." in prompt
	assert prompt.index("=== THESIS ===") < prompt.index("--- ARTICLE") < prompt.index("Return a JSON object")


def test_parse_assessment_maps_by_key_clamps_and_drops_unknown_keys():
	reply = json.dumps({
		"articles": [
			{"id": "n2", "score": -0.2, "rationale": "too low"},       # out of order on purpose
			{"id": "n1", "score": 1.4, "rationale": " too high "},
			{"id": "zzz", "score": 0.5, "rationale": "not ours"},
			{"id": "n3x", "score": 0.9, "rationale": "copy slip"},
		],
		"overall": {"score": 0.63, "read": " Read. "},
	})
	assessment = parse_assessment(reply, {"n1": "id-a", "n2": "id-b", "n3": "id-c"})
	assert [(a.article_id, a.score, a.rationale) for a in assessment.articles] == [
		("id-b", 0.0, "too low"), ("id-a", 1.0, "too high"), ("id-c", 0.9, "copy slip"),
	]
	assert assessment.score == pytest.approx(0.63)
	assert assessment.overall_read == "Read."


@pytest.mark.parametrize("returned, expected", [
	("n2", "id-b"), (" n2 ", "id-b"), ("n2x", "id-b"), ("n", None), ("n10", "id-j"), ("n1", "id-a"), ("zzz", None),
])
def test_resolve_key(returned, expected):
	keys = {f"n{n}": f"id-{chr(96 + n)}" for n in range(1, 11)}
	assert resolve_key(returned, keys) == expected


def test_assess_thesis_sends_prompt_and_parses_reply(monkeypatch):
	monkeypatch.delenv("MORNING_NOTE_STUBS")
	articles = stub_news("ZZTEST", 4)   # not a portfolio symbol: these tests delete their cache key
	sent = []
	schemas = []
	def fake_request(prompt, schema):
		sent.append(prompt)
		schemas.append(schema)
		return canned_reply(articles)
	monkeypatch.setattr(claude_client, "request_assessment", fake_request)
	key = cache_key("ZZTEST")
	assessment_cache.delete(key)   # never leave a fake reply in the real cache

	assessment = assess_thesis("ZZTEST", "THESIS BODY", articles)
	assessment_cache.delete(key)

	assert len(sent) == 1 and "THESIS BODY" in sent[0] and "--- ARTICLE id=n4 ---" in sent[0]
	assert schemas == [RESPONSE_SCHEMA]
	assert [a.article_id for a in assessment.articles] == [a.id for a in articles]
	assert assessment.articles[3].score == pytest.approx(0.5)
	assert assessment.score == pytest.approx(0.7)
	assert assessment.overall_read.startswith("Net supportive")


def test_assess_thesis_is_cached_per_symbol_and_brief_day(monkeypatch):
	monkeypatch.delenv("MORNING_NOTE_STUBS")
	articles = stub_news("ZZTEST", 3)
	calls = []
	def fake_request(prompt, schema):
		calls.append(prompt)
		return canned_reply(articles)
	monkeypatch.setattr(claude_client, "request_assessment", fake_request)
	key = cache_key("ZZTEST")
	assessment_cache.delete(key)

	first = assess_thesis("ZZTEST", "THESIS", articles)
	second = assess_thesis("ZZTEST", "THESIS", stub_news("ZZTEST", 7))   # different articles, same day: no new call

	assert len(calls) == 1
	assert first == second
	assessment_cache.delete(key)


@pytest.mark.parametrize("now, expected", [
	(NYSETime(2026, 11, 6, 5, 59), "2026-11-05"),
	(NYSETime(2026, 11, 6, 6, 0), "2026-11-06"),
	(NYSETime(2026, 11, 6, 23, 30), "2026-11-06"),
])
def test_brief_day_rolls_at_six(now, expected):
	assert brief_date(now) == expected


def test_cache_key_carries_the_model_so_providers_never_share_a_read():
	assert cache_key("AMZN") == (claude_client.CONFIG.MODEL, "AMZN", brief_date())
