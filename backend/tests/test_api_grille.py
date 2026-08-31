"""
Parcours HTTP complet en mémoire, sans base de données ni appel IA.

Vérifie que les routes exposent bien la séparation promise : régler un
poids ou un seuil passe par un chemin qui ne touche aucune évaluation.
"""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from main import app  # noqa: E402
from services import repository as repo  # noqa: E402
from store import memory_store  # noqa: E402

client = TestClient(app)

GRILLE = [
    {"libelle": "Expérience finance", "description": "Années en finance.", "poids": 30},
    {"libelle": "Diplôme", "description": "Niveau et spécialité.", "poids": 25},
    {"libelle": "Outils", "description": "Excel, Power BI.", "poids": 20},
]


@pytest.fixture(autouse=True)
def base_vierge():
    memory_store.__init__()
    yield


def _creer_offre(seuil=70):
    r = client.post(
        "/api/jobs",
        json={
            "title": "Analyste Financier",
            "description": "Fiche de poste.",
            "criteres": GRILLE,
            "seuil": seuil,
        },
    )
    assert r.status_code == 200, r.text
    return r.json()["id"]


def _seeder(job_id, email, notes):
    cand, _ = repo.enregistrer_candidature(
        job_id, email, {"nom": email.split("@")[0], "email": email}, "cv", "h", "test"
    )
    repo.enregistrer_evaluations(
        cand,
        repo.lire_grille(job_id),
        {
            "identite": {},
            "criteres": {
                cle: {"niveau": n // 20, "note": n, "justification": f"preuve {cle}"}
                for cle, n in notes.items()
            },
            "modele": "test",
            "prompt_version": "test",
        },
        1,
    )
    return cand["id"]


def test_creation_offre_pose_la_grille():
    job_id = _creer_offre()
    g = client.get(f"/api/jobs/{job_id}/grille").json()
    assert [c["cle"] for c in g["criteres"]] == ["experience_finance", "diplome", "outils"]
    assert g["seuil"] == 70
    # Les poids relatifs sont exposés ramenés à 100 %.
    assert round(sum(g["pourcentages"].values())) == 100


def test_patch_poids_reordonne_le_classement():
    job_id = _creer_offre()
    _seeder(job_id, "salma@x.ma", {"experience_finance": 40, "diplome": 100, "outils": 60})
    _seeder(job_id, "youssef@x.ma", {"experience_finance": 100, "diplome": 20, "outils": 60})

    avant = client.get(f"/api/jobs/{job_id}/results").json()
    assert [c["nom"] for c in avant["candidatures"]] == ["salma", "youssef"]

    r = client.patch(
        f"/api/jobs/{job_id}/poids",
        json={"poids": {"experience_finance": 80, "diplome": 10, "outils": 10}},
    )
    assert r.status_code == 200
    assert r.json()["impact"]["reevaluation_requise"] is False

    apres = client.get(f"/api/jobs/{job_id}/results").json()
    assert [c["nom"] for c in apres["candidatures"]] == ["youssef", "salma"]


def test_patch_seuil_change_les_statuts_sans_rien_supprimer():
    job_id = _creer_offre(seuil=70)
    _seeder(job_id, "nadia@x.ma", {"experience_finance": 60, "diplome": 60, "outils": 60})

    assert client.get(f"/api/jobs/{job_id}/results").json()["metrics"]["sous_seuil"] == 1

    client.patch(f"/api/jobs/{job_id}/seuil", json={"seuil": 55})

    res = client.get(f"/api/jobs/{job_id}/results").json()
    assert res["metrics"]["retenues"] == 1
    assert res["metrics"]["total"] == 1  # rien n'a disparu


def test_put_grille_annonce_l_impact_sans_reevaluer():
    job_id = _creer_offre()
    _seeder(job_id, "imane@x.ma", {"experience_finance": 80, "diplome": 80, "outils": 80})

    r = client.put(
        f"/api/jobs/{job_id}/grille",
        json={
            "criteres": GRILLE
            + [{"libelle": "Certification", "description": "CFA, DSCG.", "poids": 25}],
            "seuil": 70,
        },
    )
    assert r.status_code == 200
    impact = r.json()["impact"]
    assert impact["criteres_ajoutes"] == ["certification"]
    assert impact["candidatures_a_completer"] == 1

    # Le score ne s'effondre pas : il se normalise sur les critères évalués.
    ligne = client.get(f"/api/jobs/{job_id}/results").json()["candidatures"][0]
    assert ligne["score"] == 80.0
    assert ligne["criteres_manquants"] == ["certification"]


def test_fiche_reste_accessible_sous_le_seuil():
    job_id = _creer_offre(seuil=90)
    cand_id = _seeder(job_id, "karim@x.ma", {"experience_finance": 40, "diplome": 40, "outils": 40})

    f = client.get(f"/api/jobs/{job_id}/results/{cand_id}").json()
    assert f["candidature"]["statut"] == "Sous le seuil"
    assert len(f["candidature"]["detail"]) == 3
    assert all(d["justification"] for d in f["candidature"]["detail"])


def test_analyse_refusee_sans_grille():
    r = client.post("/api/jobs", json={"title": "Sans grille", "description": "x"})
    job_id = r.json()["id"]
    r = client.post(f"/api/jobs/{job_id}/analyze")
    assert r.status_code == 400
    assert "grille" in r.json()["detail"].lower()


def test_export_csv_contient_une_colonne_par_critere():
    job_id = _creer_offre()
    _seeder(job_id, "salma@x.ma", {"experience_finance": 80, "diplome": 60, "outils": 40})

    r = client.get(f"/api/jobs/{job_id}/export")
    assert r.status_code == 200
    entete, ligne = r.text.strip().splitlines()[:2]
    assert "Expérience finance (/100)" in entete
    # 80×30 + 60×25 + 40×20 sur 75 de poids = 62,7 → sous le seuil de 70.
    assert ligne.split(",")[4:6] == ["62.7", "Sous le seuil"]
    assert ligne.split(",")[6:9] == ["80", "60", "40"]  # les notes brutes, non pondérées


def test_modele_generaliste_reprend_les_quatre_criteres_historiques():
    """La grille par défaut d'avant la refonte reste disponible comme modèle."""
    modeles = {m["id"]: m for m in client.get("/api/grille/modeles").json()["modeles"]}

    g = modeles["generaliste"]
    assert g["seuil"] == 70
    assert [(c["cle"], c["poids"]) for c in g["criteres"]] == [
        ("competences", 40),
        ("experience", 30),
        ("formation", 20),
        ("soft_skills", 10),
    ]
    # Proposée en premier : c'est le point de départ neutre du formulaire.
    assert list(modeles)[0] == "generaliste"


def test_offre_creee_depuis_le_modele_generaliste_est_immediatement_notable():
    """Une fois l'offre créée, ces critères lui appartiennent comme les autres."""
    modele = client.get("/api/grille/modeles").json()["modeles"][0]
    job_id = client.post(
        "/api/jobs",
        json={
            "title": "Chef de projet",
            "description": "Poste hors filière finance ou développement.",
            "criteres": modele["criteres"],
            "seuil": modele["seuil"],
        },
    ).json()["id"]

    _seeder(
        job_id,
        "amine@x.ma",
        {"competences": 80, "experience": 60, "formation": 100, "soft_skills": 40},
    )

    ligne = client.get(f"/api/jobs/{job_id}/results").json()["candidatures"][0]
    # 80×40 + 60×30 + 100×20 + 40×10 = 7400, sur 100 de poids.
    assert ligne["score"] == 74.0
    assert ligne["statut"] == "Retenu"

    # Et ils restent repondérables gratuitement, comme n'importe quelle grille.
    client.patch(f"/api/jobs/{job_id}/poids", json={"poids": {"formation": 5}})
    assert client.get(f"/api/jobs/{job_id}/results").json()["candidatures"][0]["score"] != 74.0
