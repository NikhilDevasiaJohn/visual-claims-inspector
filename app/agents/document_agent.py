import asyncio
import logging

from app.config import MODEL, MAX_TOKENS_DOCUMENT, AGENT_TIMEOUT_SECONDS
from app.prompts import load_prompt
from app.schemas.outputs import DocumentOutput
from app.schemas.state import ClaimState
from app.utils import get_client, calculate_cost, openai_retry

logger = logging.getLogger(__name__)
_MAX_DOC_CHARS = 8_000


@openai_retry
async def _call_document_api(doc_text: str) -> tuple[DocumentOutput, int, int]:
    client = get_client()
    prompt = load_prompt("document")
    truncated = doc_text[:_MAX_DOC_CHARS]
    if len(doc_text) > _MAX_DOC_CHARS:
        truncated += "\n[... document truncated for length ...]"

    response = await client.beta.chat.completions.parse(
        model=MODEL,
        max_tokens=MAX_TOKENS_DOCUMENT,
        messages=[
            {"role": "system", "content": prompt["system"]},
            {"role": "user", "content": prompt["user_template"].format(document_text=truncated)},
        ],
        response_format=DocumentOutput,
    )
    parsed = response.choices[0].message.parsed
    usage = response.usage
    return parsed, usage.prompt_tokens, usage.completion_tokens


async def run_document_agent(state: ClaimState) -> dict:
    logger.info("[%s] document_agent: starting", state.request_id)
    try:
        doc_output, in_tok, out_tok = await asyncio.wait_for(
            _call_document_api(state.document_text), timeout=AGENT_TIMEOUT_SECONDS,
        )
        cost = calculate_cost(in_tok, out_tok)
        return {
            "document_output": doc_output,
            "tokens_used": {**state.tokens_used, "document": {"input": in_tok, "output": out_tok}},
            "estimated_cost_usd": state.estimated_cost_usd + cost,
        }
    except Exception as exc:
        logger.error("[%s] document_agent: failed — %s", state.request_id, exc)
        return {"document_error": str(exc)}