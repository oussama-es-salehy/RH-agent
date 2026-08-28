"""
Client Gemini — utilise le nouveau SDK google-genai (remplace google-generativeai déprécié).
Modèle : gemini-2.5-flash avec thinking désactivé pour les tâches JSON.
"""
import asyncio
import logging
from typing import Any

from google import genai
from google.genai import types

from config import settings
from services.openrouter_client import extract_json

logger = logging.getLogger(__name__)


class GeminiRateLimitError(Exception):
    """Gemini API a renvoyé une erreur 429 ou de quota."""


class GeminiClient:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or settings.gemini_api_key
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY est manquante")
        self.client = genai.Client(api_key=self.api_key)
        self.model_name = settings.gemini_model or "gemini-2.5-flash"

    async def generate_json(
        self,
        system_instruction: str,
        user_content: str,
        max_tokens: int = 8192,
    ) -> dict[str, Any]:
        """
        Génère une réponse JSON via l'API Gemini (nouveau SDK google-genai).

        Pour gemini-2.5-flash, le thinking est désactivé (thinking_budget=0)
        afin que tous les tokens soient disponibles pour la réponse JSON,
        évitant ainsi les troncatures observées avec l'ancien SDK.
        """
        # Construire la config avec thinking désactivé pour les modèles 2.5+
        generate_config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            max_output_tokens=max_tokens,
            thinking_config=types.ThinkingConfig(thinking_budget=0),
        )

        last_error: Exception | None = None
        max_attempts = settings.openrouter_retry_max + 1

        for attempt in range(max_attempts):
            try:
                response = await self.client.aio.models.generate_content(
                    model=self.model_name,
                    contents=user_content,
                    config=generate_config,
                )
                text_response = response.text
                try:
                    result = extract_json(text_response)
                    if not result:
                        logger.warning(
                            "Gemini returned empty JSON. Raw response (first 500 chars): %s",
                            text_response[:500] if text_response else "(empty string)"
                        )
                        raise RuntimeError(
                            "Gemini retourné un JSON vide — réponse brute: "
                            + (text_response[:200] if text_response else "(vide)")
                        )
                    return result
                except ValueError as e:
                    logger.warning(
                        "Gemini returned non-JSON. Raw (first 500): %s | Error: %s",
                        text_response[:500] if text_response else "(empty string)", e
                    )
                    raise RuntimeError(f"Gemini a retourné un JSON invalide: {e}") from e

            except RuntimeError:
                raise
            except Exception as e:
                error_msg = str(e).lower()
                if "429" in error_msg or "quota" in error_msg or "rate limit" in error_msg or "resource_exhausted" in error_msg:
                    wait = settings.openrouter_retry_delay * (2 ** attempt)
                    logger.warning(
                        "Gemini 429 — nouvelle tentative dans %ss (%s/%s)",
                        wait, attempt + 1, max_attempts,
                    )
                    await asyncio.sleep(wait)
                    last_error = GeminiRateLimitError(
                        "Limite Gemini API atteinte. "
                        "Attendez 1–2 min ou réduisez le nombre de CVs."
                    )
                    continue
                raise RuntimeError(f"Gemini Error: {e}") from e

        if last_error:
            raise last_error
        raise GeminiRateLimitError("Échec après plusieurs tentatives (429).")
