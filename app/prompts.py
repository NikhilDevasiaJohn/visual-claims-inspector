import pathlib
from functools import lru_cache
import yaml

_PROMPTS_DIR = pathlib.Path(__file__).parent / "prompts"


@lru_cache(maxsize=None)
def load_prompt(name: str) -> dict:
    path = _PROMPTS_DIR / f"{name}.yaml"
    with open(path) as f:
        return yaml.safe_load(f)



        