import json
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def load_schema() -> dict:
    schema_path = Path(__file__).resolve().parent / "schema_data.json"
    return json.loads(schema_path.read_text(encoding="utf-8"))
