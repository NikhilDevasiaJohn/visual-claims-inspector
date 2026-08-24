import hashlib
import json
import logging
import uuid

import fitz
from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel

from app.config import ALLOWED_DOC_TYPES, ALLOWED_IMAGE_TYPES, CACHE_DIR, MAX_FILE_SIZE_BYTES
from app.graph import graph
from app.schemas.state import ClaimState

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="Visual Claims Inspector", version="0.1.0")


class HealthResponse(BaseModel):
    status: str


class VerdictResponse(BaseModel):
    request_id: str
    status: str
    confidence: float
    reasoning: str
    flags: list[str]
    mismatches: list[dict]
    agreement_summary: str
    overall_alignment: str
    estimated_cost_usd: float
    tokens_used: dict


def _validate_file(upload: UploadFile, allowed_types: set[str], label: str) -> None:
    if upload.content_type not in allowed_types:
        raise HTTPException(400, f"{label} must be one of: {sorted(allowed_types)}. Got '{upload.content_type}'.")


async def _read_and_check_size(upload: UploadFile, label: str) -> bytes:
    data = await upload.read()
    if len(data) == 0:
        raise HTTPException(400, f"{label} is empty.")
    if len(data) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(400, f"{label} exceeds the {MAX_FILE_SIZE_BYTES // (1024*1024)} MB limit.")
    return data


def _extract_document_text(doc_bytes: bytes, content_type: str) -> str:
    file_hash = hashlib.sha256(doc_bytes).hexdigest()
    cache_path = CACHE_DIR / f"{file_hash}.json"
    if cache_path.exists():
        return json.loads(cache_path.read_text())["text"]
    if content_type == "application/pdf":
        pdf = fitz.open(stream=doc_bytes, filetype="pdf")
        text = "\n".join(page.get_text() for page in pdf).strip()
    else:
        text = doc_bytes.decode("utf-8", errors="replace")
    cache_path.write_text(json.dumps({"text": text}))
    return text


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok")


@app.post("/inspect-claim", response_model=VerdictResponse)
async def inspect_claim(image_file: UploadFile = File(...), document_file: UploadFile = File(...)) -> VerdictResponse:
    request_id = str(uuid.uuid4())
    logger.info("[%s] inspect-claim: received request", request_id)

    _validate_file(image_file, ALLOWED_IMAGE_TYPES, "image_file")
    _validate_file(document_file, ALLOWED_DOC_TYPES, "document_file")
    image_bytes = await _read_and_check_size(image_file, "image_file")
    doc_bytes = await _read_and_check_size(document_file, "document_file")

    document_text = _extract_document_text(doc_bytes, document_file.content_type)
    if not document_text.strip():
        raise HTTPException(400, "Could not extract any text from the document.")

    initial_state = ClaimState(image_bytes=image_bytes, image_content_type=image_file.content_type, document_text=document_text, request_id=request_id)

    try:
        raw = await graph.ainvoke(initial_state)
        # LangGraph returns a dict of state updates; reconstruct the full state
        if isinstance(raw, dict):
            final_state = ClaimState(**{**initial_state.model_dump(), **raw})
        else:
            final_state = raw
    except Exception as exc:
        logger.error("[%s] graph execution failed: %s", request_id, exc)
        raise HTTPException(500, f"Analysis pipeline failed: {exc}")

    if final_state.decision_output is None:
        raise HTTPException(500, "Pipeline completed but produced no decision. Check agent logs.")

    decision = final_state.decision_output
    recon = final_state.reconciliation_output

    return VerdictResponse(
        request_id=request_id,
        status=decision.status,
        confidence=decision.confidence,
        reasoning=decision.reasoning,
        flags=decision.flags,
        mismatches=[m.model_dump() for m in (recon.mismatches if recon else [])],
        agreement_summary=recon.agreement_summary if recon else "",
        overall_alignment=recon.overall_alignment if recon else "unknown",
        estimated_cost_usd=round(final_state.estimated_cost_usd, 6),
        tokens_used=final_state.tokens_used,
    )