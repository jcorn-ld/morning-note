import logging
import os


class CONFIG:
	STUBS_ENV_VAR = 'MORNING_NOTE_STUBS'
	LOREM = (
		'Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor incididunt ut labore et dolore '
		'magna aliqua. Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo '
		'consequat. Duis aute irure dolor in reprehenderit in voluptate velit esse cillum dolore eu fugiat nulla pariatur. '
		'Excepteur sint occaecat cupidatat non proident, sunt in culpa qui officia deserunt mollit anim id est laborum.'
	)

def stubs_enabled() -> bool:
	"""True when MORNING_NOTE_STUBS=1: client methods return lorem ipsum instead of making network calls."""
	use_stubs = os.environ.get(CONFIG.STUBS_ENV_VAR, '0') == '1'
	if use_stubs:
		logging.warning(f"Using stubs")
	return use_stubs
