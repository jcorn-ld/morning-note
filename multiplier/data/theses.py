import logging
import re
from dataclasses import dataclass
from pathlib import Path

import diskcache
import docx
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph


@dataclass
class Thesis:
	symbol: str
	side: str
	body: str
	# TODO: per-field parsing. The documents share a layout (company header, side/sector/analyst/date line,
	# one-line summary, THESIS, KEY DRIVERS, WHAT WOULD BREAK IT, UPCOMING CATALYSTS table, PRICE TARGET,
	# risk control, sources). Split `body` into those fields once a consumer needs them individually.

class CONFIG:
	THESES_EXPIRY_SECONDS = 300
	THESES_DIR = Path(__file__).resolve().parents[2] / 'assets' / 'theses'
	# e.g. "AMZN thesis (long).docx"
	FILENAME_PATTERN = re.compile(r'^(?P<symbol>[A-Za-z.\-]+) thesis \((?P<side>long|short)\)\.docx$', re.IGNORECASE)
	TABLE_CELL_SEPARATOR = ' | '

theses_cache = diskcache.Cache(directory ='_cache/theses')
@theses_cache.memoize(name='theses_cache', expire=CONFIG.THESES_EXPIRY_SECONDS)
def get_thesis(symbol) -> Thesis | None:
	logging.debug(f'reading thesis for {symbol} from {CONFIG.THESES_DIR}')
	path = thesis_path_for_symbol(symbol)
	if path is None:
		return None
	return parse_thesis(path)

def thesis_path_for_symbol(symbol) -> Path | None:
	symbol = symbol.strip().upper()
	for path in sorted(CONFIG.THESES_DIR.glob('*.docx')):
		match = CONFIG.FILENAME_PATTERN.match(path.name)
		if match and match.group('symbol').upper() == symbol:
			return path
	return None

def parse_thesis(path:Path) -> Thesis:
	match = CONFIG.FILENAME_PATTERN.match(path.name)
	if not match:
		raise ValueError(f'thesis filename does not match "SYMBOL thesis (long|short).docx": {path.name}')
	document = docx.Document(str(path))
	return Thesis(
		symbol = match.group('symbol').upper(),
		side = match.group('side').lower(),
		body = body_text(document)
	)

def body_text(document) -> str:
	"""Plain text of every paragraph and table, in document order, one block per line."""
	lines = []
	for element in document.element.body.iterchildren():
		if element.tag == qn('w:p'):
			text = Paragraph(element, document).text.strip()
			if text:
				lines.append(text)
		elif element.tag == qn('w:tbl'):
			for row in Table(element, document).rows:
				cells = [cell.text.strip() for cell in row.cells]
				if any(cells):
					lines.append(CONFIG.TABLE_CELL_SEPARATOR.join(cells))
	return '\n'.join(lines)
