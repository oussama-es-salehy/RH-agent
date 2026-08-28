from typing import Any

from services.openrouter_client import OpenRouterClient


async def parse_cv(raw_or_extracted: str | dict, client: OpenRouterClient | None = None) -> dict[str, Any]:
    llm = client or OpenRouterClient()
    if isinstance(raw_or_extracted, dict):
        payload = {"extracted_from_images": raw_or_extracted}
    else:
        payload = {"raw_text": raw_or_extracted}
    return await llm.qwen_json("parse_cv", payload)
