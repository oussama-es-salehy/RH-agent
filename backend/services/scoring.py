"""
Calcul pondéré — fonctions pures, sans base de données ni IA.

C'est l'unique implémentation de l'arithmétique du système. Elle ne
connaît que des notes brutes et des poids : changer une pondération
n'est qu'un appel de plus à ces fonctions, jamais une réévaluation.

Aucun score n'est stocké : il est recalculé ici à chaque lecture.
"""
from __future__ import annotations

from typing import Any, Iterable

# Échelle ancrée demandée à l'IA. Une échelle courte se rejoue de façon
# bien plus stable qu'une note libre sur 100, et 73 contre 76 n'aurait
# de toute façon aucune signification réelle.
NIVEAU_MAX = 5
ANCRAGES: dict[int, str] = {
    0: "aucune preuve dans le CV",
    1: "indices très faibles",
    2: "partiellement couvert",
    3: "conforme à l'attendu",
    4: "solidement au-dessus de l'attendu",
    5: "exceptionnel, dépasse largement l'attendu",
}

STATUT_RETENU = "Retenu"
STATUT_SOUS_SEUIL = "Sous le seuil"


def niveau_vers_note(niveau: int) -> int:
    """Convertit un niveau 0-5 en note 0-100."""
    return max(0, min(NIVEAU_MAX, int(niveau))) * (100 // NIVEAU_MAX)


def criteres_actifs(criteres: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Critères entrant dans le calcul : actifs et de poids non nul."""
    return [c for c in criteres if c.get("actif", True) and int(c.get("poids") or 0) > 0]


def pourcentages(criteres: Iterable[dict[str, Any]]) -> dict[str, float]:
    """
    Ramène les poids relatifs à des pourcentages qui totalisent 100.

    Le recruteur n'a jamais à faire l'appoint lui-même : il tape 3 / 2 / 1
    et obtient 50 / 33,3 / 16,7. C'est ce qui rend l'ajout ou le retrait
    d'un critère indolore.
    """
    actifs = criteres_actifs(criteres)
    total = sum(int(c["poids"]) for c in actifs)
    if total <= 0:
        return {}
    return {c["cle"]: int(c["poids"]) * 100.0 / total for c in actifs}


def calculer(
    notes: dict[str, int],
    criteres: Iterable[dict[str, Any]],
    seuil: int,
) -> dict[str, Any]:
    """
    Calcule le score global d'une candidature.

    Args:
        notes:    {clé de critère: note brute 0-100} — telles que l'IA les a produites.
        criteres: la grille courante de l'offre.
        seuil:    note à partir de laquelle le dossier est retenu.

    Un critère sans note n'est PAS compté comme zéro : il est déclaré
    manquant et sort du calcul, qui se normalise sur les critères
    réellement évalués. Un critère ajouté après coup ne fait donc
    s'effondrer aucun classement, il signale simplement un trou.
    """
    actifs = criteres_actifs(criteres)
    somme = 0.0
    poids_evalues = 0
    manquants: list[str] = []
    detail: list[dict[str, Any]] = []

    pcts = pourcentages(actifs)

    for c in actifs:
        cle = c["cle"]
        note = notes.get(cle)
        pct = pcts.get(cle, 0.0)
        if note is None:
            manquants.append(cle)
            detail.append(
                {
                    "cle": cle,
                    "libelle": c.get("libelle", cle),
                    "note": None,
                    "pourcentage": round(pct, 1),
                    "apport": None,
                }
            )
            continue
        somme += float(note) * int(c["poids"])
        poids_evalues += int(c["poids"])
        detail.append(
            {
                "cle": cle,
                "libelle": c.get("libelle", cle),
                "note": int(note),
                "pourcentage": round(pct, 1),
                "apport": round(float(note) * pct / 100.0, 1),
            }
        )

    score = round(somme / poids_evalues, 1) if poids_evalues else 0.0

    return {
        "score": score,
        "statut": statut(score, seuil) if poids_evalues else None,
        "detail": detail,
        "criteres_manquants": manquants,
        "grille_complete": not manquants,
        "evalue": poids_evalues > 0,
    }


def statut(score: float, seuil: int) -> str:
    """
    Position vis-à-vis du seuil.

    Un score ne décide de rien : ce statut ne fait que qualifier un dossier,
    il n'entraîne aucune suppression ni aucun masquage.
    """
    return STATUT_RETENU if score >= seuil else STATUT_SOUS_SEUIL
