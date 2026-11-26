from types import SimpleNamespace

import pytest

from multiplier.analysis.assessment import RESPONSE_SCHEMA
from multiplier.client import claude_client
from multiplier.client.claude_client import CONFIG, reply_text, request_assessment


def block(type, **fields):
	return SimpleNamespace(type=type, **fields)


def message(content, stop_reason="end_turn"):
	return SimpleNamespace(
		model = CONFIG.MODEL,
		content = content,
		stop_reason = stop_reason,
		stop_details = None,
		usage = SimpleNamespace(input_tokens=10, output_tokens=5),
	)


@pytest.fixture
def fake_anthropic(monkeypatch):
	"""Replaces the SDK client at its one seam; records constructor and stream arguments."""
	seen = SimpleNamespace(client_kwargs=None, stream_kwargs=None, reply=None)

	class FakeStream:
		def __enter__(self):
			return self
		def __exit__(self, *exc):
			return False
		def get_final_message(self):
			return seen.reply

	class FakeMessages:
		def stream(self, **kwargs):
			seen.stream_kwargs = kwargs
			return FakeStream()

	class FakeAnthropic:
		def __init__(self, **kwargs):
			seen.client_kwargs = kwargs
			self.beta = SimpleNamespace(messages=FakeMessages())

	monkeypatch.setattr(claude_client.anthropic, "Anthropic", FakeAnthropic)
	return seen


def test_request_shape_and_reply(fake_anthropic):
	fake_anthropic.reply = message([block("thinking", thinking=""), block("text", text='{"ok": true}')])

	assert request_assessment("THE PROMPT", RESPONSE_SCHEMA) == '{"ok": true}'

	sent = fake_anthropic.stream_kwargs
	assert sent["model"] == "claude-opus-5-5"
	assert sent["messages"] == [{"role": "user", "content": "THE PROMPT"}]
	assert sent["output_config"] == {"effort": "medium", "format": {"type": "json_schema", "schema": RESPONSE_SCHEMA}}
	assert sent["betas"] == ["server-side-fallback-2026-07-01"] and sent["fallbacks"] == "default"
	assert sent["max_tokens"] == CONFIG.MAX_TOKENS
	# Rejected by this model: sampling parameters, thinking budgets, forced tool choice, prefill.
	assert not {"temperature", "top_p", "top_k", "thinking", "tool_choice"} & set(sent)
	assert fake_anthropic.client_kwargs == {"timeout": CONFIG.TIMEOUT_SECONDS, "max_retries": CONFIG.MAX_RETRIES}


@pytest.mark.parametrize("stop_reason, expected", [("refusal", "declined"), ("max_tokens", "cut off")])
def test_refusal_and_truncation_raise(fake_anthropic, stop_reason, expected):
	fake_anthropic.reply = message([block("text", text='{"partial":')], stop_reason=stop_reason)
	with pytest.raises(RuntimeError, match=expected):
		request_assessment("THE PROMPT", RESPONSE_SCHEMA)


def test_reply_text_keeps_only_text_after_a_fallback_handoff():
	blocks = [block("thinking", thinking=""), block("text", text="partial from the first model"), block("fallback"), block("text", text='{"a":'), block("text", text=" 1}")]
	assert reply_text(blocks) == '{"a": 1}'
	assert reply_text([block("thinking", thinking="")]) == ""
