import asyncio
import logging

from app.config import MODEL, MAX_TOKENS_DECISION, AGENT_TIMEOUT_SECONDS
from app.prompts import load_prompt
from app.schemas.outputs import DecisionOutput
from app.schemas.state import ClaimState
from app.utils import get_client, calculate_cost, openai_retry

logger = logging.getLogger(__name__)


@openai_retry
async def _call_decision_api(reconciliation_json: str) -> tuple[DecisionOutput, int, int]:
    client = get_client()
    prompt = load_prompt("decision")
    response = await client.beta.chat.completions.parse(
        model=MODEL,
        max_tokens=MAX_TOKENS_DECISION,
        messages=[
            {"role": "system", "content": prompt["system"]},
            {"role": "user", "content": prompt["user_template"].format(reconciliation_json=reconciliation_json)},
        ],
        response_format=DecisionOutput,
    )
    parsed = response.choices[0].message.parsed
    usage = response.usage
    return parsed, usage.prompt_tokens, usage.completion_tokens


async def run_decision_agent(state: ClaimState) -> dict:
    logger.info("[%s] decision_agent: starting", state.request_id)
    if state.reconciliation_output is None:
        raise RuntimeError("decision_agent: reconciliation_output is missing from state")

    recon_json = state.reconciliation_output.model_dump_json(indent=2)
    decision_output, in_tok, out_tok = await asyncio.wait_for(
        _call_decision_api(recon_json), timeout=AGENT_TIMEOUT_SECONDS,
    )
    cost = calculate_cost(in_tok, out_tok)
    return {
        "decision_output": decision_output,
        "tokens_used": {**state.tokens_used, "decision": {"input": in_tok, "output": out_tok}},
        "estimated_cost_usd": state.estimated_cost_usd + cost,
    }