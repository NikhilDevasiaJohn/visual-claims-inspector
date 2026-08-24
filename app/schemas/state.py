from typing import Optional
from pydantic import BaseModel, Field

from app.schemas.outputs import VisionOutput, DocumentOutput, ReconciliationOutput, DecisionOutput


class ClaimState(BaseModel):
    image_bytes: bytes
    image_content_type: str
    document_text: str
    request_id: str

    vision_output: Optional[VisionOutput] = None
    document_output: Optional[DocumentOutput] = None
    reconciliation_output: Optional[ReconciliationOutput] = None
    decision_output: Optional[DecisionOutput] = None

    vision_error: Optional[str] = None
    document_error: Optional[str] = None

    tokens_used: dict[str, dict[str, int]] = Field(default_factory=dict)
    estimated_cost_usd: float = 0.0

    model_config = {"arbitrary_types_allowed": True}

    