import pytest

from multiplier.client.openai_client import ArticleAssessment, ThesisAssessment, assess_thesis
from multiplier.data.news import stub_news


def test_stub_assessment_scores_every_article():
	articles = stub_news("NVDA", 10)
	assessment = assess_thesis("thesis body", articles)
	assert isinstance(assessment, ThesisAssessment)
	assert all(isinstance(a, ArticleAssessment) for a in assessment.articles)
	assert [a.article_id for a in assessment.articles] == [a.id for a in articles]
	assert all(0 <= a.score <= 1 and a.rationale for a in assessment.articles)
	assert any(a.score > 0.5 for a in assessment.articles)
	assert any(a.score < 0.5 for a in assessment.articles)
	assert 0 <= assessment.score <= 1
	assert len(assessment.overall_read) > 200


def test_assess_thesis_without_stubs_is_not_wired_yet(monkeypatch):
	monkeypatch.delenv("MORNING_NOTE_STUBS")
	with pytest.raises(NotImplementedError):
		assess_thesis("thesis body", [])
