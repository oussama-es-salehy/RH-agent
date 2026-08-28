import json
from typing import Any

from agents.qwen_processor import SYSTEM_PROMPTS
from services.gemini_client import GeminiClient

_jd_cache: dict[str, dict[str, Any]] = {}


async def analyze_job_description(
    jd_text: str,
    client: GeminiClient | None = None,
    cache_key: str | None = None,
) -> dict[str, Any]:
    if cache_key and cache_key in _jd_cache:
        return _jd_cache[cache_key]

    llm = client or GeminiClient()
    system = SYSTEM_PROMPTS.get("analyze_jd", "")
    
    user_payload = json.dumps({"job_description": jd_text}, ensure_ascii=False)
    
    result = await llm.generate_json(
        system_instruction=system,
        user_content=user_payload,
    )

    if cache_key:
        _jd_cache[cache_key] = result
    return result


def get_cached_jd(cache_key: str) -> dict[str, Any] | None:
    return _jd_cache.get(cache_key)


def clear_jd_cache() -> None:
    _jd_cache.clear()
