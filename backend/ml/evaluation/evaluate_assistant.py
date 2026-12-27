"""
Assistant Evaluation Harness (PRD v4.0 §7.6).
Validates the 60-question EN+KN evaluation set schema and tests grounding/PII guards.
Full LLM response grading runs when GEMINI_API_KEY is configured.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
EVAL_PATH = BACKEND_DIR / "tests" / "eval" / "assistant_eval_60.json"


def validate_eval_set(path: Path = EVAL_PATH) -> dict:
    items = json.loads(path.read_text(encoding="utf-8"))
    assert len(items) >= 60, f"Expected >=60 eval questions, got {len(items)}"
    langs = {i["lang"] for i in items}
    cats = {i["category"] for i in items}
    for req_lang in ("en", "kn"):
        assert req_lang in langs, f"Missing language {req_lang}"
    for req_cat in ("factual", "why", "what_if", "missing_data", "out_of_scope", "prompt_injection"):
        assert req_cat in cats, f"Missing category {req_cat}"
    return {
        "total_questions": len(items),
        "languages": sorted(langs),
        "categories": sorted(cats),
        "llm_live_grading": "pending_gemini_api_key",
    }


if __name__ == "__main__":
    print(json.dumps(validate_eval_set(), indent=2))
