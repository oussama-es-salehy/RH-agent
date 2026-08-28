from typing import Any

from services.openrouter_client import OpenRouterClient


async def score_candidate(
    cv_data: dict[str, Any],
    jd_data: dict[str, Any],
    client: OpenRouterClient | None = None,
) -> dict[str, Any]:
    llm = client or OpenRouterClient()
    return await llm.qwen_json(
        "score_candidate",
        {"job_description": jd_data, "cv": cv_data},
    )
