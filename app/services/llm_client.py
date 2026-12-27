import time
from typing import Type, TypeVar
from openai import OpenAI
from pydantic import BaseModel
from app.core.config import settings

T = TypeVar('T', bound = BaseModel)

INPUT_COST_PER_1M = 0.15
OUTPUT_COST_PER_1M = 0.60

def estimate_cost_usd(tokens_in : int, tokens_out : int) -> float:
    return round((tokens_in / 1000000) * INPUT_COST_PER_1M + (tokens_out / 1000000) * OUTPUT_COST_PER_1M, 6)

def call_structured_llm(system_prompt, user_prompt, response_model : Type[T], max_tokens: int = 500) -> dict :
    client = OpenAI(api_key = settings.OPENAI_API_KEY, timeout=20.00, max_retries=2)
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
        'estimated_cost_usd' : estimate_cost_usd(token_in, tokens_out),
        'latency_ms' : latency_ms,
        'model_name' : settings.MODEL_NAME
    }
