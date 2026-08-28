import asyncio
import json
import logging
import re
from typing import Any

import httpx

from config import settings

logger = logging.getLogger(__name__)


class OpenRouterRateLimitError(Exception):
    """OpenRouter a renvoyé 429 (quota / rate limit)."""


import json_repair

def _strip_markdown_fences(text: str) -> str:
    match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    return match.group(1).strip() if match else text

def extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    text = _strip_markdown_fences(text)

    try:
        decoded = json_repair.loads(text)
        if isinstance(decoded, (dict, list)):
            return decoded
        raise ValueError("Parsed JSON is not a dictionary or list")
    except Exception as e:
        logger.error(f"Erreur de décodage JSON LLM. Texte: {text[:200]}...")
        raise ValueError(f"No valid JSON in LLM response: {e}")


class OpenRouterClient:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or settings.openrouter_api_key
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://cv-analyzer.local",
            "X-Title": "Agentic CV Analyzer",
        }

    async def chat(
        self,
        *,
        model: str,
        endpoint: str,
        system: str,
        user_content: str | list[dict[str, Any]],
        max_tokens: int = 2000,
        timeout: float = 60.0,
    ) -> str:
        messages: list[dict[str, Any]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": user_content})

        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
        }

        last_error: Exception | None = None
        max_attempts = settings.openrouter_retry_max + 1

        async with httpx.AsyncClient(timeout=timeout) as client:
            for attempt in range(max_attempts):
                response = await client.post(endpoint, json=payload, headers=self.headers)

                if response.status_code == 429:
                    wait = settings.openrouter_retry_delay * (2**attempt)
                    logger.warning(
                        "OpenRouter 429 — nouvelle tentative dans %ss (%s/%s)",
                        wait,
                        attempt + 1,
                        max_attempts,
                    )
                    await asyncio.sleep(wait)
                    last_error = OpenRouterRateLimitError(
                        "Limite OpenRouter atteinte (modèle gratuit). "
                        "Attendez 1–2 min ou réduisez le nombre de CVs."
                    )
                    continue

                if response.status_code >= 400:
                    detail = response.text[:500]
                    raise httpx.HTTPStatusError(
                        f"OpenRouter {response.status_code}: {detail}",
                        request=response.request,
                        response=response,
                    )

                data = response.json()
                return data["choices"][0]["message"]["content"]

        if last_error:
            raise last_error
        raise OpenRouterRateLimitError("Échec après plusieurs tentatives (429).")

    async def qwen_json(self, task: str, data: dict[str, Any]) -> dict[str, Any]:
        from agents.qwen_processor import SYSTEM_PROMPTS

        system = SYSTEM_PROMPTS.get(task, "Réponds uniquement en JSON valide.")
        user = json.dumps(data, ensure_ascii=False)
        text = await self.chat(
            model=settings.qwen_model,
            endpoint=settings.qwen_api_endpoint,
            system=system,
            user_content=user,
        )
        await asyncio.sleep(settings.openrouter_request_delay)
        return extract_json(text)
