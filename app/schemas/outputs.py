from typing import Literal
from pydantic import BaseModel, Field


class VisionOutput(BaseModel):
    damage_type: str
    severity: Literal["low", "medium", "high"]
    description: str
    confidence: float = Field(ge=0.0, le=1.0)


class DocumentOutput(BaseModel):
    claimed_damage: str
    coverage_type: str
    described_damage: str
    claimed_amount: str
    policy_number: str


class Mismatch(BaseModel):
    field: str
    image_says: str
    document_says: str
    severity: Literal["minor", "major"]


class ReconciliationOutput(BaseModel):
    mismatches: list[Mismatch]
    agreement_summary: str
    overall_alignment: Literal["strong", "partial", "weak"]


class DecisionOutput(BaseModel):
    status: Literal["approved", "flagged_for_review"]
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str
    flags: list[str] = Field(default_factory=list)