from collections.abc import Generator
import time
from typing import Type, TypeVar
from openai import OpenAI
from pydantic import BaseModel
from app.core.config import settings

T = TypeVar('T', bound = BaseModel)

INPUT_COST_PER_1M = 0.15
OUTPUT_COST_PER_1M = 0.60
# USD per 1M tokens (add more models here as you switch settings.MODEL_NAME)
MODEL_PRICING_PER_1M: dict[str, dict[str, float]] = {
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
}

def estimate_cost_usd(
    tokens_in: int,
    tokens_out: int,
    model: str,
) -> float:
    pricing = MODEL_PRICING_PER_1M.get(model)
    if pricing is None:
        raise ValueError(f"Missing pricing config for model: {model}")

    cost = (
        (tokens_in / 1_000_000) * pricing["input"]
        + (tokens_out / 1_000_000) * pricing["output"]
    )
    return round(cost, 6)

def call_structured_llm(system_prompt, user_prompt, response_model : Type[T], max_tokens: int = 500) -> dict :
    client = OpenAI(api_key = settings.MY_OPENAIAPI_KEY, timeout=20.00, max_retries=2)
    start = time.perf_counter()

    completion = client.chat.completions.parse(
        model = settings.MODEL_NAME,
        messages = [{'role': 'system', 'content' : system_prompt}, 
                    {'role': 'user', 'content' : user_prompt}
                    ],
        response_format = response_model,
        max_tokens = max_tokens,
        temperature = 0)

    latency_ms = int((time.perf_counter() - start) * 1000)
    choice = completion.choices[0]
    usage = completion.usage

    token_in = usage.prompt_tokens if usage else 0
    tokens_out = usage.completion_tokens if usage else 0

    return {
        'parsed' : choice.message.parsed,
        'finish_reason': choice.finish_reason,
        'tokens_in' : token_in,
        'tokens_out' : tokens_out,
        'estimated_cost_usd' : estimate_cost_usd(token_in, tokens_out, settings.MODEL_NAME),
        'latency_ms' : latency_ms,
        'model_name' : settings.MODEL_NAME
    }



def streaming_response(system_prompt: str, user_prompt: str, max_tokens : int = 500) -> Generator[dict, None, None]:
    client = OpenAI(api_key=settings.MY_OPENAIAPI_KEY, max_retries=2, timeout = 20.0)

    start = time.perf_counter()
    stream = client.chat.completions.create(
        model = settings.MODEL_NAME,
        messages = [{'role' : 'system', 'content' : system_prompt},
                    {'role' : 'user' , 'content' : user_prompt}],
        max_tokens = max_tokens,
        temperature = 0,
        stream = True, 
        stream_options = {'include_usage' : True}
    )

    tokens_in = 0
    tokens_out = 0
    finish_reason = None

    for chunk in stream :
        if chunk.choices :
            choice = chunk.choices[0]
            if choice.delta and choice.delta.content :
                yield {'type' : 'token', 'content' : choice.delta.content}
            if choice.finish_reason:
                finish_reason = choice.finish_reason
        if chunk.usage:
            tokens_in = chunk.usage.prompt_tokens
            tokens_out = chunk.usage.completion_tokens
    latency_ms = int((time.perf_counter() - start) * 1000)

    yield {
        'type' : 'done',
        'finish_reason' : finish_reason,
        'tokens_in' : tokens_in,
        'tokens_out' : tokens_out,
        'latency_ms' : latency_ms,
        'model' : settings.MODEL_NAME,
        'estimated_cost_usd' : estimate_cost_usd(tokens_in, tokens_out, settings.MODEL_NAME)
    }

    