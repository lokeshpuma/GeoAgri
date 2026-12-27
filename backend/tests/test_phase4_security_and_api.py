"""PRD v4.0 Phase 4 tests: security, CORS allow-list, error sanitizer, v4 endpoints."""
from fastapi.testclient import TestClient

from app.main import app
from app.core.security import sanitize_source_error

client = TestClient(app)


def test_p2_1_cors_uses_explicit_allowlist_not_wildcard():
    resp = client.options(
        "/api/v1/health",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert resp.headers.get("access-control-allow-origin") != "*"

    ok_resp = client.options(
        "/api/v1/health",
        headers={
            "Origin": "https://geoagri-ai.vercel.app",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert ok_resp.headers.get("access-control-allow-origin") == "https://geoagri-ai.vercel.app"


def test_p2_2_sanitize_source_error_hides_internals():
    assert sanitize_source_error("gee", RuntimeError("secret /path/to/gee-key.json missing")) == "SOURCE_UNCONFIGURED"
    assert sanitize_source_error("nasa", TimeoutError("Read timed out at https://internal")) == "SOURCE_TIMEOUT"
    assert sanitize_source_error("soil", RuntimeError("psycopg password=secret")) == "SOURCE_FETCH_FAILED"


def test_v4_what_if_and_feedback_endpoints():
    wi = client.post(
        "/api/v1/what-if",
        json={
            "environment": {"rainfall_mm": 650.0, "temp_mean_c": 26.0, "ph": 6.5, "is_arable": 1.0, "is_water": 0.0},
            "season": "kharif",
            "goal": "least_water",
            "limit": 5,
        },
    )
    assert wi.status_code == 200
    data = wi.json()
    assert data["goal"] == "least_water"
    assert data["weights_used"]["irrigation_cost"] == 0.35
    assert len(data["recommendations"]) > 0
    assert len(data["explanations"]) == len(data["recommendations"])

    # Feedback works truthfully even when Supabase is unconfigured
    fb = client.post(
        "/api/v1/feedback",
        json={"kind": "wrong_result", "message": "Test plot is actually agricultural"},
    )
    assert fb.status_code == 201
    assert fb.json()["status"] in ("saved", "queued_local")

    # Protected plot endpoints require auth
    unauth = client.get("/api/v1/plots")
    assert unauth.status_code == 401
