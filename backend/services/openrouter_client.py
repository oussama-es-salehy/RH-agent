"""
OpenRouter — utilisé uniquement par l'extraction par image (modèle Gemma),
qui effectue ses propres appels HTTP dans agents/image_extractor.py.

Le scoring passe par Gemini (services/gemini_client.py).
"""


class OpenRouterRateLimitError(Exception):
    """OpenRouter a renvoyé 429 (quota / rate limit)."""
