import pathlib

from dotenv import load_dotenv

load_dotenv(pathlib.Path(__file__).parent.parent / ".env")

MODEL = "gpt-4o-mini"

COST_INPUT_PER_1K = 0.000150
COST_OUTPUT_PER_1K = 0.000600

MAX_TOKENS_VISION = 512
MAX_TOKENS_DOCUMENT = 768
MAX_TOKENS_RECONCILIATION = 512
MAX_TOKENS_DECISION = 256

IMAGE_MAX_EDGE_PX = 512
IMAGE_DETAIL = "low"

AGENT_TIMEOUT_SECONDS = 60
RETRY_MAX_ATTEMPTS = 3
RETRY_WAIT_MIN = 1.0
RETRY_WAIT_MAX = 8.0

MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
ALLOWED_DOC_TYPES = {"application/pdf", "text/plain"}

PROJECT_ROOT = pathlib.Path(__file__).parent.parent
CACHE_DIR = PROJECT_ROOT / "data" / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

SAMPLES_DIR = PROJECT_ROOT / "data" / "samples"
SAMPLES_DIR.mkdir(parents=True, exist_ok=True)