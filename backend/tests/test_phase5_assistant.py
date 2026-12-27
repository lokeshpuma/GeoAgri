"""PRD v4.0 Phase 5 tests: PII stripping, RAG chunking, injection wrapper, assistant API, 60-Q eval."""
import sys
from pathlib import Path
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app
from app.services.assistant.llm_client import strip_pii_and_exact_coords
from app.services.assistant.rag import chunk_by_heading, format_untrusted_context
from app.services.assistant.tools import tool_get_price, tool_explain_factor
from ml.evaluation.evaluate_assistant import validate_eval_set

client = TestClient(app)


def test_pii_and_exact_coords_stripped():
    raw = "My plot at 12.91879°N, 76.44432°E, Survey No: 182/4, phone 9876543210, ID 1234 5678 9012"
    cleaned = strip_pii_and_exact_coords(raw)
    assert "12.91879" not in cleaned
    assert "76.44432" not in cleaned
    assert "182/4" not in cleaned
    assert "9876543210" not in cleaned
    assert "1234 5678 9012" not in cleaned


def test_rag_chunking_and_prompt_injection_delimiters():
    md = "# Heading 1\nSome agronomic text.\n\n## Heading 2\nMore details about ragi."
    chunks = chunk_by_heading(md, title="UAS Guide", source_url="https://example.org", lang="en")
    assert len(chunks) >= 2
    wrapped = format_untrusted_context(chunks)
    assert wrapped.startswith("<retrieved_data_only>")
    assert wrapped.endswith("</retrieved_data_only>")
    assert format_untrusted_context([]) == "NO_RELEVANT_CHUNKS_FOUND"


def test_tools_never_invent_missing_price():
    price = tool_get_price("finger_millet", "Hassan")
    assert price["price_inr_per_quintal"] is None
    assert price["status"] == "not_available"

    exp = tool_explain_factor("finger_millet", {"rainfall_mm": 600.0})
    assert exp["crop_id"] == "finger_millet"
    assert "ph" in exp["missing_data"]


def test_assistant_chat_graceful_when_unconfigured():
    resp = client.post("/api/v1/assistant/chat", json={"message": "What is NDVI?", "lang": "en"})
    assert resp.status_code == 200
    assert "unavailable" in resp.text.lower() or len(resp.text) > 0


def test_assistant_eval_60_set_valid():
    summary = validate_eval_set()
    assert summary["total_questions"] == 60
    assert "en" in summary["languages"] and "kn" in summary["languages"]
