import pytest

from services.openrouter_client import extract_json


def test_extract_json_handles_trailing_commas_and_markdown_code_fence():
    payload = '''```json
{
  "titre": "Ingénieur en Intelligence Artificielle",
  "competences_techniques": [
    {
      "nom": "Python",
      "niveau_attendu": 100,
    },
  ],
}
```'''

    result = extract_json(payload)

    assert result["titre"] == "Ingénieur en Intelligence Artificielle"
    assert result["competences_techniques"][0]["nom"] == "Python"


def test_extract_json_raises_helpful_error_for_non_json_content():
    with pytest.raises(ValueError, match="No valid JSON"):
        extract_json("bonjour ceci n'est pas du JSON")


def test_extract_json_recovers_unterminated_string_and_missing_braces():
    payload = '{"titre": "Ingénieur IA / Machine Learning", "competences_techniques": [{"nom": "Python", "niveau_attendu": 100}, {"nom": "Scikit-learn", "niveau_attendu": 80}], "description": "Analyse de modèles de ML'

    result = extract_json(payload)

    assert result["titre"] == "Ingénieur IA / Machine Learning"
    assert result["competences_techniques"][1]["nom"] == "Scikit-learn"
    assert result["description"] == "Analyse de modèles de ML"


def test_extract_json_ignores_trailing_text_after_valid_json():
    payload = '{"titre":"Développeur IA / Ingénieur Machine Learning","competences_techniques":[{"nom":"Python","niveau_attendu":90},{"nom":"Scikit-learn","niveau_attendu":80}],"description":"Analyse de modèles"} extraneous text after JSON'

    result = extract_json(payload)

    assert result["titre"] == "Développeur IA / Ingénieur Machine Learning"
    assert result["competences_techniques"][0]["niveau_attendu"] == 90
