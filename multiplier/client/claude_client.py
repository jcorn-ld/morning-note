import logging

import anthropic


class CONFIG:
	MODEL = 'claude-opus-5-5'
	EFFORT = 'medium'            # low | medium | high | xhigh | max; set explicitly so a default change cannot move it
	MAX_TOKENS = 32000           # thinking plus a rationale for up to 100 articles; streamed, so no HTTP timeout risk
	TIMEOUT_SECONDS = 180
	MAX_RETRIES = 2
	# A request declined by the safety classifiers is re-run server-side on Anthropic's recommended model.
	FALLBACK_BETA = 'server-side-fallback-2026-07-01'
	FALLBACKS = 'default'

def request_assessment(prompt:str, schema:dict) -> str:
	"""Sends the prompt and returns the model's raw JSON text, constrained to `schema`."""
	logging.debug(f'requesting assessment from {CONFIG.MODEL} ({len(prompt)} chars)')
	client = anthropic.Anthropic(timeout=CONFIG.TIMEOUT_SECONDS, max_retries=CONFIG.MAX_RETRIES)
	with client.beta.messages.stream(
		model = CONFIG.MODEL,
		max_tokens = CONFIG.MAX_TOKENS,
		betas = [CONFIG.FALLBACK_BETA],
		fallbacks = CONFIG.FALLBACKS,
		output_config = {'effort': CONFIG.EFFORT, 'format': {'type': 'json_schema', 'schema': schema}},
		messages = [{'role': 'user', 'content': prompt}],
	) as stream:
		message = stream.get_final_message()
	usage = message.usage
	logging.info(f'{message.model} usage: input={usage.input_tokens} output={usage.output_tokens} stop={message.stop_reason}')
	if message.stop_reason == 'refusal':
		raise RuntimeError(f'{message.model} declined the request: {message.stop_details}')
	if message.stop_reason == 'max_tokens':
		raise RuntimeError(f'{message.model} reply was cut off at {CONFIG.MAX_TOKENS} tokens')
	return reply_text(message.content)

def reply_text(blocks) -> str:
	"""The answer's text. Thinking blocks are skipped; text streamed before a fallback hand-off is discarded."""
	parts = []
	for block in blocks:
		if block.type == 'fallback':
			parts = []
		elif block.type == 'text':
			parts.append(block.text)
	return ''.join(parts)
