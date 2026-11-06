from pathlib import Path

import pytest

from multiplier.data.positions import get_positions
from multiplier.data.theses import CONFIG, Thesis, get_thesis, parse_thesis, thesis_path_for_symbol


def test_thesis_path_for_symbol_matches_case_insensitively():
	path = thesis_path_for_symbol("amzn")
	assert path == CONFIG.THESES_DIR / "AMZN thesis (long).docx"


def test_thesis_path_for_unknown_symbol_is_none():
	assert thesis_path_for_symbol("ZZZZ") is None
	assert get_thesis.__wrapped__("ZZZZ") is None


def test_parse_thesis_reads_symbol_side_and_body():
	thesis = parse_thesis(CONFIG.THESES_DIR / "BAX thesis (short).docx")
	assert isinstance(thesis, Thesis)
	assert thesis.symbol == "BAX"
	assert thesis.side == "short"
	assert thesis.body.startswith("Baxter International Inc. (BAX)")
	for heading in ("THESIS", "KEY DRIVERS", "WHAT WOULD BREAK IT", "UPCOMING CATALYSTS", "PRICE TARGET"):
		assert heading in thesis.body


def test_body_includes_tables_in_document_order():
	body = parse_thesis(CONFIG.THESES_DIR / "AMZN thesis (long).docx").body
	catalysts = body.index("UPCOMING CATALYSTS")
	target = body.index("PRICE TARGET")
	table_rows = [line for line in body[catalysts:target].splitlines() if CONFIG.TABLE_CELL_SEPARATOR in line]
	assert table_rows, "catalyst table rows should appear between the two headings"


def test_parse_thesis_rejects_unexpected_filename(tmp_path):
	with pytest.raises(ValueError):
		parse_thesis(tmp_path / "notes.docx")


def test_every_position_has_a_thesis_with_matching_side():
	for position in get_positions.__wrapped__():
		thesis = get_thesis.__wrapped__(position.symbol)
		assert thesis is not None, position.symbol
		assert thesis.side == position.side, position.symbol
		assert len(thesis.body) > 500, position.symbol
