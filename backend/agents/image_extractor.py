import asyncio
import base64
import json
import logging
import re
from typing import Any

import httpx

from config import settings
from services.openrouter_client import OpenRouterRateLimitError

logger = logging.getLogger(__name__)


EXTRACTION_PROMPT = """Extrais toutes les données importantes de cette image de CV.
Retourne un JSON structuré avec:
- texte_extrait (string)
- entites: {noms, emails, telephones, dates}
- competences (liste)
- experiences (liste brève)
- formations
- toute autre info pertinente
Réponds uniquement en JSON valide."""


def _parse_json_content(content: str) -> dict[str, Any]:
    content = content.strip()
    if content.startswith("{"):
        return json.loads(content)
    match = re.search(r"\{[\s\S]*\}", content)
    if match:
        return json.loads(match.group())
    return {"texte_extrait": content, "raw": content}


async def extract_data_from_images(images: list[bytes], api_key: str | None = None) -> dict[str, Any]:
    key = api_key or settings.openrouter_api_key
    if not key:
        return {"images_processed": 0, "extracted_data": [], "error": "OPENROUTER_API_KEY manquante"}

    results: list[dict[str, Any]] = []
    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://cv-analyzer.local",
        "X-Title": "Agentic CV Analyzer",
    }

    async with httpx.AsyncClient(timeout=90.0) as client:
        for idx, image_bytes in enumerate(images):
            if idx > 0:
                await asyncio.sleep(settings.openrouter_request_delay)

            b64_image = base64.b64encode(image_bytes).decode("utf-8")
            payload = {
                "model": settings.gemma_model,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/png;base64,{b64_image}"},
                            },
                            {"type": "text", "text": EXTRACTION_PROMPT},
                        ],
                    }
                ],
                "max_tokens": 2000,
            }

            content = None
            last_status = None
            for attempt in range(settings.openrouter_retry_max + 1):
                response = await client.post(
                    settings.gemma_api_endpoint, json=payload, headers=headers
                )
                last_status = response.status_code
                if response.status_code == 429:
                    wait = settings.openrouter_retry_delay * (2**attempt)
                    logger.warning("Gemma 429 — attente %ss", wait)
                    await asyncio.sleep(wait)
                    continue
                if response.status_code == 200:
                    content = response.json()["choices"][0]["message"]["content"]
                    break
                results.append({"error": response.text, "status": response.status_code})
                break

            if content:
                results.append(_parse_json_content(content))
            elif last_status == 429:
                raise OpenRouterRateLimitError(
                    "Limite OpenRouter (Gemma) — mettez ENABLE_IMAGE_EXTRACTION=false ou attendez."
                )

    merged_text = "\n".join(
        r.get("texte_extrait", r.get("text", "")) if isinstance(r, dict) else str(r) for r in results
    )
    return {
        "images_processed": len(images),
        "extracted_data": results,
        "merged_text": merged_text,
    }
