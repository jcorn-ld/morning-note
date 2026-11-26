import logging

import openai


class CONFIG:
	MODEL = 'gpt-5.5'
	REASONING_EFFORT = 'medium'
	TIMEOUT_SECONDS = 180
	MAX_RETRIES = 2

def request_assessment(prompt:str, schema:dict) -> str:
	"""Sends the prompt and returns the model's raw JSON text, constrained to `schema`."""
	logging.debug(f'requesting assessment from {CONFIG.MODEL} ({len(prompt)} chars)')
	client = openai.OpenAI(timeout=CONFIG.TIMEOUT_SECONDS, max_retries=CONFIG.MAX_RETRIES)
	response = client.responses.create(
		model = CONFIG.MODEL,
		reasoning = {'effort': CONFIG.REASONING_EFFORT},
		input = prompt,
		text = {'format': {'type': 'json_schema', 'name': 'thesis_assessment', 'strict': True, 'schema': schema}},
	)
	usage = response.usage
	logging.info(f'{CONFIG.MODEL} usage: input={usage.input_tokens} output={usage.output_tokens} total={usage.total_tokens}')
	return response.output_text
