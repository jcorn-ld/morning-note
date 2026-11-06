"""
Display rules for a 0..1 thesis-support score. Scores above 0.5 support the thesis.
The percent shown is the strength of the stated verdict, so 0.47 renders as DOESN'T SUPPORT THESIS 53%.
"""

from django import template

register = template.Library()

THRESHOLD = 0.5
SUPPORTS_LABEL = "SUPPORTS THESIS"
AGAINST_LABEL = "DOESN'T SUPPORT THESIS"


def supports(score) -> bool:
	return float(score) > THRESHOLD


@register.filter
def verdict_label(score) -> str:
	return SUPPORTS_LABEL if supports(score) else AGAINST_LABEL


@register.filter
def verdict_percent(score) -> int:
	score = float(score)
	strength = score if supports(score) else 1 - score
	return round(strength * 100)


@register.filter
def verdict_class(score) -> str:
	return "supports" if supports(score) else "against"
