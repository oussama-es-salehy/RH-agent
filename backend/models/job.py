"""Schémas d'entrée/sortie des offres et de leur grille d'évaluation."""
from __future__ import annotations

import re
import unicodedata

from pydantic import BaseModel, Field, field_validator


def slugifier(libelle: str) -> str:
    """Transforme un libellé en clé stable ('Expérience finance' → 'experience_finance')."""
    sans_accents = "".join(
        c for c in unicodedata.normalize("NFD", libelle) if unicodedata.category(c) != "Mn"
    )
    cle = re.sub(r"[^a-z0-9]+", "_", sans_accents.lower()).strip("_")
    return cle or "critere"


class CritereIn(BaseModel):
    """Un critère tel que le recruteur le définit."""

    cle: str | None = None
    libelle: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=1, max_length=600)
    poids: int = Field(ge=0, le=1000)

    @field_validator("libelle", "description")
    @classmethod
    def _nettoyer(cls, v: str) -> str:
        return v.strip()

    def cle_effective(self) -> str:
        return self.cle or slugifier(self.libelle)


class GrilleIn(BaseModel):
    """Grille complète d'une offre : les critères et le seuil."""

    criteres: list[CritereIn] = Field(min_length=1, max_length=15)
    seuil: int = Field(default=70, ge=0, le=100)

    @field_validator("criteres")
    @classmethod
    def _poids_non_nuls(cls, v: list[CritereIn]) -> list[CritereIn]:
        if sum(c.poids for c in v) <= 0:
            raise ValueError("Au moins un critère doit avoir un poids supérieur à zéro.")
        cles = [c.cle_effective() for c in v]
        if len(set(cles)) != len(cles):
            raise ValueError("Deux critères portent le même nom.")
        return v


class JobCreate(BaseModel):
    """Création d'une offre, avec sa grille. La grille est facultative :
    sans elle, l'offre est créée mais aucune évaluation n'est possible."""

    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    criteres: list[CritereIn] = Field(default_factory=list, max_length=15)
    seuil: int = Field(default=70, ge=0, le=100)


class SeuilIn(BaseModel):
    """Modification du seuil seul — gratuite, aucun recalcul IA."""

    seuil: int = Field(ge=0, le=100)


class PoidsIn(BaseModel):
    """Modification des poids seuls — gratuite, aucun recalcul IA."""

    poids: dict[str, int]

    @field_validator("poids")
    @classmethod
    def _valider(cls, v: dict[str, int]) -> dict[str, int]:
        if not v:
            raise ValueError("Aucun poids fourni.")
        for cle, p in v.items():
            if p < 0 or p > 1000:
                raise ValueError(f"Poids invalide pour « {cle} ».")
        return v
