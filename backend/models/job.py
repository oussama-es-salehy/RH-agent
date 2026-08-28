from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class JobCreate(BaseModel):
    title: str
    description: str


class JobResponse(BaseModel):
    id: UUID
    title: str
    description: str
    jd_structured: dict[str, Any] | None = None
    created_at: datetime | None = None


class JobStructured(BaseModel):
    titre: str = ""
    competences_techniques: list[dict[str, Any]] = Field(default_factory=list)
    soft_skills: list[str] = Field(default_factory=list)
    annees_experience_min: int = 0
    criteres_eliminatoires: list[str] = Field(default_factory=list)
