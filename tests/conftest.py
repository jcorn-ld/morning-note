import pytest


@pytest.fixture(autouse=True)
def stubs_on(monkeypatch):
	"""Tests never reach the network: client methods return lorem ipsum unless a test turns stubs off."""
	monkeypatch.setenv("MORNING_NOTE_STUBS", "1")
