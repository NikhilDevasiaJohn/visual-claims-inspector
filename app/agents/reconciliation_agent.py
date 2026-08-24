import asyncio
import logging

from app.config import MODEL, MAX_TOKENS_RECONCILIATION, AGENT_TIMEOUT_SECONDS
from app.prompts import load_prompt
from app.schemas.outputs import ReconciliationOutput
from app.schemas.state import ClaimState
from app.utils import get_client, calculate_cost, openai_retry

logger = logging.getLogger(__name__)


@openai_retry
async def _call_reconciliation_api(vision_json: str, document_json: str) -> tuple[ReconciliationOutput, int, int]:
    client = get_client()
    prompt = load_prompt("reconciliation")
    response = await client.beta.chat.completions.parse(
        model=MODEL,
        max_tokens=MAX_TOKENS_RECONCILIATION,
        messages=[
            {"role": "system", "content": prompt["system"]},
            {"role": "user", "content": prompt["user_template"].format(vision_json=vision_json, document_json=document_json)},
        ],
        response_format=ReconciliationOutput,
    )
    parsed = response.choices[0].message.parsed
    usage = response.usage
    return parsed, usage.prompt_tokens, usage.completion_tokens


async def run_reconciliation_agent(state: ClaimState) -> dict:
    logger.info("[%s] reconciliation_agent: starting", state.request_id)
    if state.vision_output is None or state.document_output is None:
        missing = []
        if state.vision_output is None:
            missing.append(f"vision ({state.vision_error or 'unknown error'})")
        if state.document_output is None:
            missing.append(f"document ({state.document_error or 'unknown error'})")
        raise RuntimeError(f"Cannot reconcile — upstream agents failed: {', '.join(missing)}")

    vision_json = state.vision_output.model_dump_json(indent=2)
    doc_json = state.document_output.model_dump_json(indent=2)
    reconciliation_output, in_tok, out_tok = await asyncio.wait_for(
        _call_reconciliation_api(vision_json, doc_json), timeout=AGENT_TIMEOUT_SECONDS,
    )
    cost = calculate_cost(in_tok, out_tok)
    return {
        "reconciliation_output": reconciliation_output,
        "tokens_used": {**state.tokens_used, "reconciliation": {"input": in_tok, "output": out_tok}},
        "estimated_cost_usd": state.estimated_cost_usd + cost,
    }