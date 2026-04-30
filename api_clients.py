import os
import time
from typing import Any


def _extract_openai_text(response: Any) -> str:
    text = getattr(response, 'output_text', None)
    if text:
        return text
    try:
        chunks = []
        for item in response.output:
            content = getattr(item, 'content', None) or []
            for part in content:
                part_text = getattr(part, 'text', None)
                if part_text:
                    chunks.append(part_text)
        return ''.join(chunks)
    except Exception:
        return str(response)


def call_openai(model: str, system_prompt: str, user_prompt: str, reasoning_effort: str = 'high', temperature: float | None = None) -> dict:
    from openai import OpenAI

    api_key = os.environ.get('OPENAI_API_KEY')
    if not api_key:
        raise RuntimeError('OPENAI_API_KEY is not set')

    client = OpenAI(api_key=api_key)
    kwargs = {
        'model': model,
        'input': [
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': user_prompt},
        ],
        'reasoning': {'effort': reasoning_effort},
    }
    # GPT 5 family models may reject temperature. Only pass it for non GPT 5 models.
    if temperature is not None and not model.startswith('gpt-5'):
        kwargs['temperature'] = temperature

    response = client.responses.create(**kwargs)
    usage = getattr(response, 'usage', None)
    usage_dict = None
    if usage is not None:
        usage_dict = {
            'input_tokens': getattr(usage, 'input_tokens', None),
            'output_tokens': getattr(usage, 'output_tokens', None),
            'total_tokens': getattr(usage, 'total_tokens', None),
        }
    return {
        'text': _extract_openai_text(response),
        'usage': usage_dict,
        'response_id': getattr(response, 'id', None),
    }


def call_gemini(model: str, system_prompt: str, user_prompt: str, temperature: float = 0.0, thinking_budget: int | None = None) -> dict:
    from google import genai
    from google.genai import types

    api_key = os.environ.get('GEMINI_API_KEY')
    if not api_key:
        raise RuntimeError('GEMINI_API_KEY is not set')

    client = genai.Client(api_key=api_key)
    config_kwargs = {
        'system_instruction': system_prompt,
        'temperature': temperature,
    }
    if thinking_budget is not None:
        config_kwargs['thinking_config'] = types.ThinkingConfig(thinking_budget=thinking_budget)

    response = client.models.generate_content(
        model=model,
        contents=user_prompt,
        config=types.GenerateContentConfig(**config_kwargs),
    )
    usage = getattr(response, 'usage_metadata', None)
    usage_dict = None
    if usage is not None:
        usage_dict = {
            'prompt_token_count': getattr(usage, 'prompt_token_count', None),
            'candidates_token_count': getattr(usage, 'candidates_token_count', None),
            'total_token_count': getattr(usage, 'total_token_count', None),
        }
    return {
        'text': getattr(response, 'text', '') or '',
        'usage': usage_dict,
        'response_id': getattr(response, 'response_id', None),
    }


def sleep_with_backoff(attempt: int, base_seconds: float = 2.0, max_seconds: float = 60.0) -> None:
    wait = min(max_seconds, base_seconds * (2 ** max(0, attempt - 1)))
    time.sleep(wait)
