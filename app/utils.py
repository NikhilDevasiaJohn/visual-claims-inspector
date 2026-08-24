import base64
import io
import logging

from openai import AsyncOpenAI, RateLimitError, APITimeoutError, APIConnectionError
from PIL import Image
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.config import IMAGE_MAX_EDGE_PX, RETRY_MAX_ATTEMPTS, RETRY_WAIT_MIN, RETRY_WAIT_MAX, COST_INPUT_PER_1K, COST_OUTPUT_PER_1K

logger = logging.getLogger(__name__)
_client: AsyncOpenAI | None = None


def get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI()
    return _client


def resize_image(image_bytes: bytes, content_type: str) -> str:
    img = Image.open(io.BytesIO(image_bytes))
    img.thumbnail((IMAGE_MAX_EDGE_PX, IMAGE_MAX_EDGE_PX), Image.LANCZOS)
    fmt = content_type.split("/")[-1].upper()
    if fmt == "JPG":
        fmt = "JPEG"
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    return f"data:{content_type};base64,{b64}"


def calculate_cost(input_tokens: int, output_tokens: int) -> float:
    return (input_tokens / 1000 * COST_INPUT_PER_1K) + (output_tokens / 1000 * COST_OUTPUT_PER_1K)


openai_retry = retry(
    stop=stop_after_attempt(RETRY_MAX_ATTEMPTS),
    wait=wait_exponential(min=RETRY_WAIT_MIN, max=RETRY_WAIT_MAX),
    retry=retry_if_exception_type((RateLimitError, APITimeoutError, APIConnectionError)),
    reraise=True,
)