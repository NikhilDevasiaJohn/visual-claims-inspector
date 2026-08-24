import asyncio
import logging

from app.config import MODEL, MAX_TOKENS_VISION, AGENT_TIMEOUT_SECONDS
from app.prompts import load_prompt
from app.schemas.outputs import VisionOutput
from app.schemas.state import ClaimState
from app.utils import get_client, resize_image, calculate_cost, openai_retry

logger = logging.getLogger(__name__)


@openai_retry
async def _call_vision_api(image_data_uri: str) -> tuple[VisionOutput, int, int]:
    client = get_client()
    prompt = load_prompt("vision")
    response = await client.beta.chat.completions.parse(
        model=MODEL,
        max_tokens=MAX_TOKENS_VISION,
        messages=[
            {"role": "system", "content": prompt["system"]},
            {"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": image_data_uri, "detail": "low"}},
                {"type": "text", "text": prompt["user"]},
            ]},
        ],
        response_format=VisionOutput,
    )
    parsed = response.choices[0].message.parsed
    usage = response.usage
    return parsed, usage.prompt_tokens, usage.completion_tokens


async def run_vision_agent(state: ClaimState) -> dict:
    logger.info("[%s] vision_agent: starting", state.request_id)
    try:
        image_uri = resize_image(state.image_bytes, state.image_content_type)
        vision_output, in_tok, out_tok = await asyncio.wait_for(
            _call_vision_api(image_uri), timeout=AGENT_TIMEOUT_SECONDS,
        )
        cost = calculate_cost(in_tok, out_tok)
        return {
            "vision_output": vision_output,
            "tokens_used": {**state.tokens_used, "vision": {"input": in_tok, "output": out_tok}},
            "estimated_cost_usd": state.estimated_cost_usd + cost,
        }
    except Exception as exc:
        logger.error("[%s] vision_agent: failed — %s", state.request_id, exc)
        return {"vision_error": str(exc)}