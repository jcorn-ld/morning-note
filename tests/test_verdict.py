import pytest

from web.templatetags.verdict import verdict_class, verdict_label, verdict_percent


@pytest.mark.parametrize("score, label, percent, css", [
	(0.63, "SUPPORTS THESIS", 63, "supports"),
	(0.47, "DOESN'T SUPPORT THESIS", 53, "against"),
	(0.5, "DOESN'T SUPPORT THESIS", 50, "against"),
	(1.0, "SUPPORTS THESIS", 100, "supports"),
	(0.0, "DOESN'T SUPPORT THESIS", 100, "against"),
	(0.826, "SUPPORTS THESIS", 83, "supports"),
])
def test_verdict_filters(score, label, percent, css):
	assert verdict_label(score) == label
	assert verdict_percent(score) == percent
	assert verdict_class(score) == css
