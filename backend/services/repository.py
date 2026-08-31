"""
Couche métier : grille, candidatures, classement.

Aiguille vers Supabase quand il est disponible, vers la mémoire sinon —
les deux backends exposent les mêmes méthodes, les routes n'ont donc
jamais à savoir lequel répond.

C'est ici que vivent les règles :
  - un changement de poids ou de seuil ne touche aucune évaluation ;
  - un critère retiré est désactivé, jamais supprimé ;
  - une candidature n'existe qu'une fois par offre ;
  - le score est recalculé à la lecture, jamais stocké.
"""
from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone
from typing import Any

from models.job import CritereIn
from services import scoring
from services.supabase_client import db_service
from store import memory_store

logger = logging.getLogger(__name__)

ETAT_EN_ATTENTE = "en_attente"
ETAT_EVALUEE = "evaluee"
ETAT_ECHEC = "echec"


def _maintenant() -> str:
    return datetime.now(timezone.utc).isoformat()


def backend():
    """Le stockage effectivement utilisé."""
    return db_service if db_service.ready else memory_store


# ─── Offres ──────────────────────────────────────────────────


def resolve_job(job_id: str) -> dict | None:
    job = backend().get_job(job_id)
    if job and backend() is db_service:
        memory_store.register_job(job)
    return job


def list_jobs() -> list[dict]:
    jobs = backend().list_jobs()
    if backend() is db_service:
        for j in jobs:
            memory_store.register_job(j)
    return jobs


def creer_offre(
    title: str,
    description: str,
    criteres: list[CritereIn],
    seuil: int,
) -> dict:
    """Crée une offre et pose sa grille dans la foulée."""
    b = backend()
    job = b.create_job(title, description, seuil)
    for ordre, c in enumerate(criteres):
        b.insert_critere(
            job["id"],
            {
                "cle": c.cle_effective(),
                "libelle": c.libelle,
                "description": c.description,
                "poids": c.poids,
                "ordre": ordre,
                "description_version": 1,
            },
        )
    if b is db_service:
        memory_store.register_job(job)
    return job


# ─── Grille ──────────────────────────────────────────────────


def lire_grille(job_id: str, tous: bool = False) -> list[dict]:
    return backend().list_criteres(job_id, tous=tous)


def definir_seuil(job_id: str, seuil: int) -> dict | None:
    """Gratuit : aucune évaluation n'est touchée, le statut se redéduit à la lecture."""
    return backend().update_job(job_id, {"seuil": seuil})


def definir_poids(job_id: str, poids: dict[str, int]) -> list[dict]:
    """
    Gratuit : les notes brutes ne dépendent d'aucun poids.
    C'est le cœur de la demande — zéro appel IA, zéro écriture sur les évaluations.
    """
    b = backend()
    criteres = b.list_criteres(job_id, tous=True)
    par_cle = {c["cle"]: c for c in criteres}
    for cle, p in poids.items():
        c = par_cle.get(cle)
        if c is None:
            continue
        b.update_critere(c["id"], {"poids": int(p)})
    return b.list_criteres(job_id)


def remplacer_grille(
    job_id: str, criteres: list[CritereIn], seuil: int | None = None
) -> dict[str, Any]:
    """
    Applique une grille complète et rend compte de l'impact.

    Distingue les changements gratuits (poids, libellé, ordre, retrait) de
    ceux qui demandent une réévaluation (ajout, reformulation de la consigne).
    """
    b = backend()
    existants = {c["cle"]: c for c in b.list_criteres(job_id, tous=True)}
    voulus = {c.cle_effective(): c for c in criteres}

    ajoutes: list[str] = []
    reformules: list[str] = []
    retires: list[str] = []

    for ordre, (cle, entrant) in enumerate(voulus.items()):
        actuel = existants.get(cle)
        if actuel is None:
            b.insert_critere(
                job_id,
                {
                    "cle": cle,
                    "libelle": entrant.libelle,
                    "description": entrant.description,
                    "poids": entrant.poids,
                    "ordre": ordre,
                    "description_version": 1,
                },
            )
            ajoutes.append(cle)
            continue

        champs: dict[str, Any] = {
            "libelle": entrant.libelle,
            "poids": entrant.poids,
            "ordre": ordre,
        }
        if not actuel.get("actif", True):
            # Réactivation d'un critère précédemment retiré : ses anciennes
            # notes sont toujours là et redeviennent valables.
            champs["actif"] = True
            champs["desactive_le"] = None
        if (actuel.get("description") or "").strip() != entrant.description.strip():
            champs["description"] = entrant.description
            champs["description_version"] = int(actuel.get("description_version") or 1) + 1
            reformules.append(cle)
        b.update_critere(actuel["id"], champs)

    for cle, actuel in existants.items():
        if cle not in voulus and actuel.get("actif", True):
            b.desactiver_critere(actuel["id"])
            retires.append(cle)

    champs_job: dict[str, Any] = {}
    if seuil is not None:
        champs_job["seuil"] = seuil
    if ajoutes or retires:
        job = b.get_job(job_id) or {}
        champs_job["grille_version"] = int(job.get("grille_version") or 1) + 1
    if champs_job:
        b.update_job(job_id, champs_job)

    return {
        "criteres": b.list_criteres(job_id),
        "impact": impact(
            job_id, ajoutes=ajoutes, reformules=reformules, retires=retires
        ),
    }


def impact(
    job_id: str,
    ajoutes: list[str] | None = None,
    reformules: list[str] | None = None,
    retires: list[str] | None = None,
) -> dict[str, Any]:
    """
    Ce que la grille courante implique pour les candidatures déjà reçues.

    Rien n'est jamais réévalué automatiquement : cette fonction se contente
    de compter, l'action reste explicite côté recruteur.
    """
    lignes = classement(job_id)["candidatures"]
    a_completer = [
        c for c in lignes if c["etat"] == ETAT_EVALUEE and c["criteres_manquants"]
    ]
    obsoletes = [
        c for c in lignes if c["etat"] == ETAT_EVALUEE and c["criteres_obsoletes"]
    ]
    echecs = [c for c in lignes if c["etat"] == ETAT_ECHEC]

    return {
        "criteres_ajoutes": ajoutes or [],
        "criteres_reformules": reformules or [],
        "criteres_retires": retires or [],
        "candidatures_a_completer": len(a_completer),
        "candidatures_consigne_perimee": len(obsoletes),
        "candidatures_en_echec": len(echecs),
        "reevaluation_requise": bool(a_completer or obsoletes),
    }


# ─── Candidatures ────────────────────────────────────────────


def empreinte_de(email: str | None, cv_hash: str) -> str:
    """
    Ce qui identifie « la même candidature » sur une offre.

    L'e-mail normalisé d'abord — il rattrape le même candidat arrivé par
    deux canaux avec deux fichiers différents. À défaut, l'empreinte du
    fichier, qui ne rattrape que le fichier strictement identique.
    """
    if email and "@" in email:
        return email.strip().lower()
    return f"sha256:{cv_hash}"


def hash_fichier(donnees: bytes) -> str:
    return hashlib.sha256(donnees).hexdigest()


def enregistrer_candidature(
    job_id: str,
    empreinte: str,
    identite: dict[str, Any],
    cv_texte: str,
    cv_hash: str,
    canal: str,
) -> tuple[dict, bool]:
    """
    Crée la candidature, ou reconnaît un doublon.

    Un second envoi ne réécrit pas le dossier : il est tracé dans `canaux`
    et ignoré. Le recruteur garde la main pour forcer une réévaluation.
    """
    b = backend()
    existante = b.trouver_candidature(job_id, empreinte)
    if existante:
        canaux = list(existante.get("canaux") or [])
        canaux.append({"canal": canal, "recu_le": _maintenant(), "cv_hash": cv_hash})
        b.update_candidature(existante["id"], {"canaux": canaux})
        existante["canaux"] = canaux
        return existante, False

    row = {
        "job_id": job_id,
        "empreinte": empreinte,
        "nom": identite.get("nom"),
        "email": identite.get("email"),
        "telephone": identite.get("telephone"),
        "cv_texte": cv_texte,
        "cv_hash": cv_hash,
        "canaux": [{"canal": canal, "recu_le": _maintenant(), "cv_hash": cv_hash}],
        "etat": ETAT_EN_ATTENTE,
        "tentatives": 0,
    }
    try:
        return b.insert_candidature(row), True
    except Exception as e:
        # Course entre deux canaux simultanés : la contrainte d'unicité de la
        # base a tranché, on relit le gagnant.
        logger.info("Doublon rattrapé par la contrainte d'unicité : %s", e)
        existante = b.trouver_candidature(job_id, empreinte)
        if existante:
            return existante, False
        raise


def marquer_echec(cand: dict, erreur: str) -> None:
    """Un échec technique n'est PAS un refus : état distinct, dossier conservé."""
    backend().update_candidature(
        cand["id"],
        {
            "etat": ETAT_ECHEC,
            "tentatives": int(cand.get("tentatives") or 0) + 1,
            "derniere_erreur": erreur[:500],
        },
    )


def enregistrer_evaluations(
    cand: dict,
    criteres: list[dict[str, Any]],
    resultat: dict[str, Any],
    grille_version: int,
) -> int:
    """Persiste les notes brutes. Aucun score global n'est écrit."""
    par_cle = {c["cle"]: c for c in criteres}
    lignes = []
    for cle, item in resultat.get("criteres", {}).items():
        critere = par_cle.get(cle)
        if critere is None:
            continue
        lignes.append(
            {
                "candidature_id": cand["id"],
                "critere_id": critere["id"],
                "niveau": item["niveau"],
                "note": item["note"],
                "justification": item["justification"],
                "modele": resultat.get("modele"),
                "prompt_version": resultat.get("prompt_version"),
                "grille_version": grille_version,
                "description_version": int(critere.get("description_version") or 1),
            }
        )

    b = backend()
    b.upsert_evaluations(lignes)

    champs: dict[str, Any] = {
        "etat": ETAT_EVALUEE,
        "tentatives": int(cand.get("tentatives") or 0) + 1,
        "derniere_erreur": None,
        "grille_version": grille_version,
        "evaluee_le": _maintenant(),
    }
    identite = resultat.get("identite") or {}
    for champ_src, champ_dst in (("nom", "nom"), ("email", "email"), ("telephone", "telephone")):
        valeur = identite.get(champ_src)
        if valeur and not cand.get(champ_dst):
            champs[champ_dst] = valeur
    b.update_candidature(cand["id"], champs)
    return len(lignes)


# ─── Lecture : classement et fiche ───────────────────────────


def _assembler(job: dict, criteres: list[dict], cands: list[dict], evals: list[dict]):
    """Recolle notes brutes et grille courante, puis calcule — à la lecture."""
    par_id = {c["id"]: c for c in criteres}
    notes_par_cand: dict[str, dict[str, int]] = {}
    evals_par_cand: dict[str, dict[str, dict]] = {}
    obsoletes_par_cand: dict[str, list[str]] = {}

    for e in evals:
        critere = par_id.get(e["critere_id"])
        if critere is None:
            continue  # évaluation d'un critère désactivé : conservée, hors calcul
        cle = critere["cle"]
        cid = e["candidature_id"]
        notes_par_cand.setdefault(cid, {})[cle] = e["note"]
        evals_par_cand.setdefault(cid, {})[cle] = e
        if int(e.get("description_version") or 1) < int(
            critere.get("description_version") or 1
        ):
            obsoletes_par_cand.setdefault(cid, []).append(cle)

    seuil = int(job.get("seuil") or 70)
    lignes = []
    for cand in cands:
        cid = cand["id"]
        calcul = scoring.calculer(notes_par_cand.get(cid, {}), criteres, seuil)
        lignes.append(
            {
                "id": cid,
                "nom": cand.get("nom"),
                "email": cand.get("email"),
                "telephone": cand.get("telephone"),
                "etat": cand.get("etat"),
                "tentatives": cand.get("tentatives"),
                "derniere_erreur": cand.get("derniere_erreur"),
                "canaux": cand.get("canaux") or [],
                "score": calcul["score"] if cand.get("etat") == ETAT_EVALUEE else None,
                "statut": calcul["statut"] if cand.get("etat") == ETAT_EVALUEE else None,
                "detail": calcul["detail"],
                "criteres_manquants": calcul["criteres_manquants"],
                "criteres_obsoletes": obsoletes_par_cand.get(cid, []),
                "grille_complete": calcul["grille_complete"],
                "_evals": evals_par_cand.get(cid, {}),
            }
        )

    # Les échecs techniques restent visibles, rangés en fin de liste : ils
    # n'ont pas de score, pas parce qu'ils valent zéro mais parce qu'ils
    # n'ont pas été évalués.
    lignes.sort(key=lambda l: (l["score"] is None, -(l["score"] or 0)))
    return lignes, seuil


def classement(job_id: str) -> dict[str, Any]:
    b = backend()
    job = b.get_job(job_id)
    if job is None:
        return {"job": None, "candidatures": []}

    criteres = b.list_criteres(job_id)
    cands = b.list_candidatures(job_id)
    evals = b.list_evaluations([c["id"] for c in cands])
    lignes, seuil = _assembler(job, criteres, cands, evals)

    evaluees = [l for l in lignes if l["etat"] == ETAT_EVALUEE]
    scores = [l["score"] for l in evaluees if l["score"] is not None]

    for l in lignes:
        l.pop("_evals", None)

    return {
        "job": job,
        "seuil": seuil,
        "criteres": criteres,
        "pourcentages": {
            cle: round(p, 1) for cle, p in scoring.pourcentages(criteres).items()
        },
        "metrics": {
            "total": len(lignes),
            "evaluees": len(evaluees),
            "retenues": sum(1 for l in evaluees if l["statut"] == scoring.STATUT_RETENU),
            "sous_seuil": sum(
                1 for l in evaluees if l["statut"] == scoring.STATUT_SOUS_SEUIL
            ),
            "en_echec": sum(1 for l in lignes if l["etat"] == ETAT_ECHEC),
            "en_attente": sum(1 for l in lignes if l["etat"] == ETAT_EN_ATTENTE),
            "score_moyen": round(sum(scores) / len(scores), 1) if scores else 0,
            "grille_incomplete": sum(1 for l in evaluees if l["criteres_manquants"]),
        },
        "candidatures": lignes,
    }


def fiche(job_id: str, cand_id: str) -> dict[str, Any] | None:
    """
    Décomposition complète d'une candidature.

    Reste intégralement consultable pour un dossier sous le seuil : c'est
    ce qui permet d'expliquer pourquoi un candidat n'a pas été retenu.
    """
    b = backend()
    job = b.get_job(job_id)
    cand = b.get_candidature(job_id, cand_id)
    if job is None or cand is None:
        return None

    criteres_actifs = b.list_criteres(job_id)
    criteres_tous = b.list_criteres(job_id, tous=True)
    evals = b.list_evaluations([cand_id])

    lignes, seuil = _assembler(job, criteres_actifs, [cand], evals)
    ligne = lignes[0]
    par_cle_eval = ligne.pop("_evals", {})

    detail = []
    for item in ligne["detail"]:
        e = par_cle_eval.get(item["cle"]) or {}
        detail.append(
            {
                **item,
                "niveau": e.get("niveau"),
                "justification": e.get("justification"),
                "obsolete": item["cle"] in ligne["criteres_obsoletes"],
                "modele": e.get("modele"),
                "evalue_le": e.get("evalue_le"),
            }
        )

    # Critères désactivés : hors calcul, mais leurs notes restent lisibles.
    par_id = {c["id"]: c for c in criteres_tous}
    archives = []
    cles_actives = {c["cle"] for c in criteres_actifs}
    for e in evals:
        critere = par_id.get(e["critere_id"])
        if critere is None or critere["cle"] in cles_actives:
            continue
        archives.append(
            {
                "cle": critere["cle"],
                "libelle": critere["libelle"],
                "note": e["note"],
                "niveau": e["niveau"],
                "justification": e.get("justification"),
                "desactive_le": critere.get("desactive_le"),
            }
        )

    return {
        "job": job,
        "seuil": seuil,
        "candidature": {**ligne, "detail": detail, "criteres_archives": archives},
    }
