"""
Extraction robuste de JSON depuis une réponse LLM.

Les modèles ajoutent régulièrement des clôtures Markdown, des virgules
traînantes ou du texte après le JSON. `json_repair` absorbe ces défauts.

⚠️ Limite connue (constat F-04) : json_repair ne distingue pas un JSON
légèrement mal formé d'un JSON tronqué. Une réponse coupée est réparée en
dictionnaire partiel. L'appelant doit valider la complétude du résultat.
"""
import logging
import re
from typing import Any

import json_repair

logger = logging.getLogger(__name__)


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
        logger.error("Erreur de décodage JSON LLM. Texte: %s...", text[:200])
        raise ValueError(f"No valid JSON in LLM response: {e}")
