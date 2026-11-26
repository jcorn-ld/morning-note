from types import SimpleNamespace

from multiplier.analysis.assessment import RESPONSE_SCHEMA
from multiplier.client import openai_client
from multiplier.client.openai_client import CONFIG, request_assessment


def test_request_shape_and_reply(monkeypatch):
	"""The alternate provider keeps the same request_assessment(prompt, schema) contract as the Claude client."""
	calls = []

	class FakeResponses:
		def create(self, **kwargs):
			calls.append(kwargs)
			usage = SimpleNamespace(input_tokens=10, output_tokens=5, total_tokens=15)
			return SimpleNamespace(output_text='{"ok": true}', usage=usage)

	class FakeOpenAI:
		def __init__(self, **kwargs):
			self.responses = FakeResponses()

	monkeypatch.setattr(openai_client.openai, "OpenAI", FakeOpenAI)

	assert request_assessment("THE PROMPT", RESPONSE_SCHEMA) == '{"ok": true}'
	assert calls[0]["model"] == CONFIG.MODEL and calls[0]["input"] == "THE PROMPT"
	assert calls[0]["text"]["format"]["schema"] is RESPONSE_SCHEMA
	assert calls[0]["text"]["format"]["strict"] is True
