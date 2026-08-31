"""
Vérifie les comportements demandés, sans base de données ni appel IA.

Chaque test correspond à une exigence formulée par le recruteur.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from models.job import CritereIn  # noqa: E402
from services import repository as repo  # noqa: E402
from services import scoring  # noqa: E402
from store import memory_store  # noqa: E402

GRILLE = [
    CritereIn(libelle="Expérience finance", description="Années en finance.", poids=30),
    CritereIn(libelle="Diplôme", description="Niveau et spécialité.", poids=25),
    CritereIn(libelle="Outils", description="Excel, Power BI, SAP.", poids=20),
]
CLES = ["experience_finance", "diplome", "outils"]


@pytest.fixture(autouse=True)
def base_vierge():
    memory_store.__init__()
    yield


def _offre(seuil=70, criteres=None):
    return repo.creer_offre("Analyste Financier", "Fiche de poste.", criteres or GRILLE, seuil)


def _candidat(job_id, email, notes: dict[str, int]):
    """Crée une candidature et pose ses notes brutes, comme le ferait l'IA."""
    cand, _ = repo.enregistrer_candidature(
        job_id, repo.empreinte_de(email, "h" + email), {"nom": email.split("@")[0], "email": email},
        "texte du cv", "h" + email, "test",
    )
    criteres = repo.lire_grille(job_id)
    resultat = {
        "identite": {},
        "criteres": {
            cle: {"niveau": n // 20, "note": n, "justification": f"preuve {cle}"}
            for cle, n in notes.items()
        },
        "modele": "test",
        "prompt_version": "test",
    }
    repo.enregistrer_evaluations(cand, criteres, resultat, 1)
    return cand


def _scores(job_id):
    return {c["nom"]: c["score"] for c in repo.classement(job_id)["candidatures"]}


def _ordre(job_id):
    return [c["nom"] for c in repo.classement(job_id)["candidatures"]]


# ─── Le point central : changer un poids ne coûte rien ───────


def test_changer_un_poids_reordonne_sans_toucher_aux_evaluations():
    job = _offre()
    # Salma est la mieux diplômée, Youssef le plus expérimenté.
    _candidat(job["id"], "salma@x.ma", {"experience_finance": 40, "diplome": 100, "outils": 60})
    _candidat(job["id"], "youssef@x.ma", {"experience_finance": 100, "diplome": 20, "outils": 60})

    assert _ordre(job["id"]) == ["salma", "youssef"]
    avant = dict(memory_store.evaluations)

    # Le recruteur décide que l'expérience prime.
    repo.definir_poids(job["id"], {"experience_finance": 80, "diplome": 10, "outils": 10})

    assert _ordre(job["id"]) == ["youssef", "salma"]
    # Aucune évaluation n'a été relue, réécrite ou supprimée.
    assert memory_store.evaluations == avant


def test_changer_le_seuil_ne_touche_ni_les_notes_ni_la_liste():
    job = _offre(seuil=70)
    _candidat(job["id"], "nadia@x.ma", {"experience_finance": 60, "diplome": 60, "outils": 60})

    assert _classement_statut(job["id"], "nadia") == scoring.STATUT_SOUS_SEUIL
    repo.definir_seuil(job["id"], 55)
    assert _classement_statut(job["id"], "nadia") == scoring.STATUT_RETENU
    # Le dossier n'a ni disparu ni changé de note.
    assert _scores(job["id"])["nadia"] == 60.0
    assert len(memory_store.evaluations) == 3


def _classement_statut(job_id, nom):
    return next(c["statut"] for c in repo.classement(job_id)["candidatures"] if c["nom"] == nom)


def test_le_score_n_est_jamais_stocke():
    job = _offre()
    _candidat(job["id"], "karim@x.ma", {"experience_finance": 80, "diplome": 80, "outils": 80})
    stocke = memory_store.candidatures[next(iter(memory_store.candidatures))]
    assert "score" not in stocke and "statut" not in stocke
    assert all("score" not in e for e in memory_store.evaluations.values())


# ─── Ajouter un critère après coup ───────────────────────────


def test_critere_ajoute_cree_un_trou_pas_un_zero():
    job = _offre()
    _candidat(job["id"], "imane@x.ma", {"experience_finance": 80, "diplome": 80, "outils": 80})
    assert _scores(job["id"])["imane"] == 80.0

    nouvelle = GRILLE + [CritereIn(libelle="Certification", description="CFA, DSCG.", poids=25)]
    resultat = repo.remplacer_grille(job["id"], nouvelle, seuil=70)

    ligne = repo.classement(job["id"])["candidatures"][0]
    # Le score se normalise sur les critères réellement évalués : il ne chute pas.
    assert ligne["score"] == 80.0
    assert ligne["criteres_manquants"] == ["certification"]
    assert ligne["grille_complete"] is False
    # L'impact est annoncé, mais rien n'a été réévalué.
    assert resultat["impact"]["criteres_ajoutes"] == ["certification"]
    assert resultat["impact"]["candidatures_a_completer"] == 1
    assert resultat["impact"]["reevaluation_requise"] is True


def test_retirer_un_critere_est_gratuit_et_conserve_l_historique():
    job = _offre()
    _candidat(job["id"], "karim@x.ma", {"experience_finance": 100, "diplome": 0, "outils": 100})

    repo.remplacer_grille(job["id"], GRILLE[:1] + GRILLE[2:], seuil=70)  # « Diplôme » retiré

    ligne = repo.classement(job["id"])["candidatures"][0]
    assert ligne["score"] == 100.0             # recalculé aussitôt, sans réévaluation
    assert ligne["criteres_manquants"] == []   # pas un trou : le critère n'existe plus

    # La note retirée reste lisible sur la fiche.
    fiche = repo.fiche(job["id"], ligne["id"])
    archives = {a["cle"]: a for a in fiche["candidature"]["criteres_archives"]}
    assert archives["diplome"]["note"] == 0
    assert archives["diplome"]["justification"] == "preuve diplome"


def test_reformuler_une_consigne_signale_les_notes_perimees():
    job = _offre()
    _candidat(job["id"], "salma@x.ma", {"experience_finance": 80, "diplome": 80, "outils": 80})

    modifiee = [
        CritereIn(libelle="Expérience finance", description="Uniquement en audit externe.", poids=30),
        GRILLE[1],
        GRILLE[2],
    ]
    resultat = repo.remplacer_grille(job["id"], modifiee, seuil=70)

    ligne = repo.classement(job["id"])["candidatures"][0]
    # La note reste comptée — pas d'effondrement silencieux — mais elle est signalée.
    assert ligne["score"] == 80.0
    assert ligne["criteres_obsoletes"] == ["experience_finance"]
    assert resultat["impact"]["criteres_reformules"] == ["experience_finance"]


# ─── Dédoublonnage et multi-offres ───────────────────────────


def test_une_candidature_n_existe_qu_une_fois_par_offre():
    job = _offre()
    empreinte = repo.empreinte_de("salma@x.ma", "hash1")

    _, cree1 = repo.enregistrer_candidature(
        job["id"], empreinte, {"email": "salma@x.ma"}, "cv", "hash1", "email"
    )
    cand2, cree2 = repo.enregistrer_candidature(
        job["id"], empreinte, {"email": "salma@x.ma"}, "cv autre version", "hash2", "jobboard"
    )

    assert cree1 is True and cree2 is False
    assert len(repo.backend().list_candidatures(job["id"])) == 1
    # Le second envoi est tracé, pas appliqué.
    assert [c["canal"] for c in cand2["canaux"]] == ["email", "jobboard"]
    assert cand2["cv_texte"] == "cv"


def test_sans_email_le_dedoublonnage_retombe_sur_le_fichier():
    assert repo.empreinte_de(None, "abc") == "sha256:abc"
    assert repo.empreinte_de("  Salma@X.MA ", "abc") == "salma@x.ma"


def test_un_candidat_sur_deux_offres_obtient_deux_notes_independantes():
    finance = _offre()
    dev = repo.creer_offre(
        "Développeur",
        "Fiche.",
        [
            CritereIn(libelle="Stack technique", description="React, Node.", poids=70),
            CritereIn(libelle="Diplôme", description="Informatique.", poids=30),
        ],
        70,
    )

    _candidat(finance["id"], "salma@x.ma", {"experience_finance": 90, "diplome": 90, "outils": 90})
    _candidat(dev["id"], "salma@x.ma", {"stack_technique": 10, "diplome": 90})

    assert _scores(finance["id"])["salma"] == 90.0
    assert _scores(dev["id"])["salma"] == 34.0


# ─── Un score ne décide de rien, une panne ne bloque rien ────


def test_un_dossier_sous_le_seuil_reste_entierement_consultable():
    job = _offre(seuil=70)
    _candidat(job["id"], "karim@x.ma", {"experience_finance": 30, "diplome": 30, "outils": 30})

    ligne = repo.classement(job["id"])["candidatures"][0]
    assert ligne["statut"] == scoring.STATUT_SOUS_SEUIL

    fiche = repo.fiche(job["id"], ligne["id"])["candidature"]
    assert len(fiche["detail"]) == 3
    assert all(d["justification"] for d in fiche["detail"])


def test_un_echec_est_distinct_d_un_refus_et_n_arrete_pas_le_lot():
    job = _offre()
    bon = _candidat(job["id"], "salma@x.ma", {"experience_finance": 90, "diplome": 90, "outils": 90})
    casse, _ = repo.enregistrer_candidature(
        job["id"], "omar@x.ma", {"email": "omar@x.ma"}, "cv", "h", "email"
    )
    repo.marquer_echec(casse, "PDF illisible")

    res = repo.classement(job["id"])
    par_nom = {c["id"]: c for c in res["candidatures"]}

    assert par_nom[bon["id"]]["score"] == 90.0            # le lot a continué
    echec = par_nom[casse["id"]]
    assert echec["etat"] == repo.ETAT_ECHEC
    assert echec["score"] is None and echec["statut"] is None   # pas « rejeté »
    assert echec["derniere_erreur"] == "PDF illisible"
    assert res["metrics"]["en_echec"] == 1
    # Il reste dans la liste, rangé après les candidatures évaluées.
    assert res["candidatures"][-1]["id"] == casse["id"]


# ─── Reproductibilité : la grille contraint l'IA ─────────────


def test_les_poids_relatifs_sont_ramenes_a_cent():
    criteres = [
        {"cle": "a", "poids": 3, "actif": True},
        {"cle": "b", "poids": 2, "actif": True},
        {"cle": "c", "poids": 1, "actif": True},
    ]
    pcts = scoring.pourcentages(criteres)
    assert round(sum(pcts.values())) == 100
    assert round(pcts["a"]) == 50


def test_l_ia_ne_peut_ni_inventer_ni_omettre_un_critere():
    from agents.evaluator import _valider

    criteres = [{"cle": "diplome"}, {"cle": "outils"}]
    brut = {
        "criteres": {
            "diplome": {"niveau": 4, "justification": "Master."},
            "motivation": {"niveau": 5, "justification": "Critère inventé."},
            # « outils » est omis
        }
    }
    valide = _valider(brut, criteres)

    assert "motivation" not in valide          # inventé → jeté
    assert "outils" not in valide              # omis → trou, surtout pas un zéro
    assert valide["diplome"]["note"] == 80     # échelle ancrée : 4 × 20
