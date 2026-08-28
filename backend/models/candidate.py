from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class CandidateScore(BaseModel):
    score_global: int = Field(ge=0, le=100)
    scores_domaines: dict[str, int] = Field(default_factory=dict)
    points_forts: list[str] = Field(default_factory=list)
    points_faibles: list[str] = Field(default_factory=list)
    tag: str = "Moyen"
    recommandation: str = "À considérer"


class CandidateStructured(BaseModel):
    nom_complet: str = ""
    email: str = ""
    telephone: str = ""
    annees_experience: int = 0
    competences_techniques: list[dict[str, Any]] = Field(default_factory=list)
    experiences: list[dict[str, Any]] = Field(default_factory=list)
    formations: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


class CandidateResponse(BaseModel):
    id: UUID
    job_id: UUID
    name: str | None = None
    email: str | None = None
    role: str | None = None
    score_global: int | None = None
    scores_domaines: dict[str, int] | None = None
    tag: str | None = None
    recommandation: str | None = None
    summary: str | None = None
    points_forts: list[str] | None = None
    points_faibles: list[str] | None = None
    created_at: datetime | None = None


class AnalysisResult(BaseModel):
    candidate: CandidateResponse
    structured_cv: dict[str, Any] | None = None
