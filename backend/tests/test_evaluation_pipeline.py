"""
Chaîne complète d'évaluation avec un modèle simulé.

Vérifie ce qui se passe entre la réponse brute du modèle et le classement :
filtrage contre la grille, stockage des notes brutes, isolation des pannes,
et complétion d'un critère ajouté après coup.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents import aggregator  # noqa: E402
from models.job import CritereIn  # noqa: E402
from services import repository as repo  # noqa: E402
from store import memory_store  # noqa: E402

GRILLE = [
    CritereIn(libelle="Expérience finance", description="Années en finance.", poids=30),
    CritereIn(libelle="Diplôme", description="Niveau et spécialité.", poids=25),
]


class FauxModele:
    """Rejoue des réponses préparées à la place de l'API Gemini."""

    def __init__(self, reponses):
        self.reponses = list(reponses)
        self.appels = 0

    async def generate_json(self, system_instruction, user_content, max_tokens=None):
        self.appels += 1
        reponse = self.reponses.pop(0)
        if isinstance(reponse, Exception):
            raise reponse
        # On garde la consigne pour pouvoir l'inspecter dans les tests.
        self.derniere_consigne = system_instruction
        return reponse


@pytest.fixture(autouse=True)
def base_vierge(monkeypatch):
    memory_store.__init__()
    monkeypatch.setattr(aggregator.settings, "gemini_api_key", "test")
    monkeypatch.setattr(aggregator, "analyze_job_description", _pas_de_jd)
    yield


async def _pas_de_jd(*a, **k):
    return {}


def _brancher(monkeypatch, faux):
    monkeypatch.setattr(aggregator, "GeminiClient", lambda *a, **k: faux)


def _offre(criteres=None):
    return repo.creer_offre("Analyste", "Fiche de poste.", criteres or GRILLE, 70)


def _candidature(job_id, email="salma@x.ma"):
    cand, _ = repo.enregistrer_candidature(
        job_id, email, {"email": email}, "Texte du CV.", "hash", "test"
    )
    return cand


def _reponse(notes, nom="Salma Bennani"):
    return {
        "nom_complet": nom,
        "email": "salma@x.ma",
        "criteres": {
            cle: {"niveau": n, "justification": f"preuve {cle}"} for cle, n in notes.items()
        },
    }


@pytest.mark.anyio
async def test_evaluation_complete_puis_classement(monkeypatch):
    job = _offre()
    _candidature(job["id"])
    faux = FauxModele([_reponse({"experience_finance": 4, "diplome": 3})])
    _brancher(monkeypatch, faux)

    lot = await aggregator.evaluer_lot(job["id"])
    assert (lot["evaluees"], lot["echecs"]) == (1, 0)

    ligne = repo.classement(job["id"])["candidatures"][0]
    assert ligne["nom"] == "Salma Bennani"
    # Échelle ancrée : niveau 4 → 80, niveau 3 → 60.
    assert (80 * 30 + 60 * 25) / 55 == pytest.approx(ligne["score"], abs=0.05)
    assert ligne["statut"] == "Retenu"


@pytest.mark.anyio
async def test_la_consigne_envoyee_ne_contient_que_la_grille(monkeypatch):
    job = _offre()
    _candidature(job["id"])
    faux = FauxModele([_reponse({"experience_finance": 3, "diplome": 3})])
    _brancher(monkeypatch, faux)

    await aggregator.evaluer_lot(job["id"])

    consigne = faux.derniere_consigne
    assert '"experience_finance"' in consigne and '"diplome"' in consigne
    assert "Années en finance." in consigne
    # L'échelle est imposée, le modèle n'invente pas la sienne.
    assert "aucune preuve dans le CV" in consigne


@pytest.mark.anyio
async def test_un_critere_invente_est_ignore_un_oubli_reste_un_trou(monkeypatch):
    job = _offre()
    _candidature(job["id"])
    faux = FauxModele(
        [
            {
                "nom_complet": "Salma",
                "criteres": {
                    "experience_finance": {"niveau": 4, "justification": "4 ans."},
                    "motivation": {"niveau": 5, "justification": "Critère inventé."},
                    # « diplome » est omis
                },
            }
        ]
    )
    _brancher(monkeypatch, faux)

    await aggregator.evaluer_lot(job["id"])

    ligne = repo.classement(job["id"])["candidatures"][0]
    assert ligne["criteres_manquants"] == ["diplome"]
    # Le score se normalise sur le seul critère évalué, il ne devient pas 80×30/55.
    assert ligne["score"] == 80.0
    assert all("motivation" not in (e.get("critere_id") or "") for e in memory_store.evaluations.values())


@pytest.mark.anyio
async def test_une_panne_n_arrete_pas_le_lot(monkeypatch):
    job = _offre()
    _candidature(job["id"], "salma@x.ma")
    _candidature(job["id"], "omar@x.ma")
    faux = FauxModele(
        [
            RuntimeError("PDF illisible"),
            _reponse({"experience_finance": 4, "diplome": 4}, nom="Omar"),
        ]
    )
    _brancher(monkeypatch, faux)

    lot = await aggregator.evaluer_lot(job["id"])
    assert (lot["evaluees"], lot["echecs"]) == (1, 1)

    res = repo.classement(job["id"])
    echec = next(c for c in res["candidatures"] if c["etat"] == "echec")
    assert echec["score"] is None and echec["statut"] is None  # pas « rejeté »
    assert echec["derniere_erreur"] == "PDF illisible"
    assert res["metrics"]["evaluees"] == 1


@pytest.mark.anyio
async def test_completer_un_critere_ajoute_ne_redemande_que_lui(monkeypatch):
    job = _offre()
    _candidature(job["id"])
    faux = FauxModele([_reponse({"experience_finance": 4, "diplome": 4})])
    _brancher(monkeypatch, faux)
    await aggregator.evaluer_lot(job["id"])
    assert faux.appels == 1

    repo.remplacer_grille(
        job["id"],
        GRILLE + [CritereIn(libelle="Certification", description="CFA, DSCG.", poids=20)],
        seuil=70,
    )
    assert repo.impact(job["id"])["candidatures_a_completer"] == 1

    faux2 = FauxModele([{"criteres": {"certification": {"niveau": 2, "justification": "DSCG."}}}])
    _brancher(monkeypatch, faux2)
    lot = await aggregator.evaluer_lot(job["id"])

    assert lot["evaluees"] == 1 and faux2.appels == 1
    # Seul le critère manquant a été demandé, pas le CV entier.
    assert '"certification"' in faux2.derniere_consigne
    assert '"experience_finance"' not in faux2.derniere_consigne

    ligne = repo.classement(job["id"])["candidatures"][0]
    assert ligne["criteres_manquants"] == []
    assert ligne["detail"][2]["note"] == 40


@pytest.fixture
def anyio_backend():
    return "asyncio"
