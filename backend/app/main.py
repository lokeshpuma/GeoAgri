"""
GeoAgri AI Backend Main Entrypoint.
Initializes FastAPI app, CORS middleware, routes, and crop registry loading.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1 import predict, field, health, land, v4, assistant
from app.core.config import get_settings
from app.core.security import RateLimitMiddleware

settings = get_settings()

app = FastAPI(
    title="GeoAgri AI – Karnataka Agricultural Intelligence API",
    description="Explainable, plot-level agricultural decision-support API (Karnataka first; other regions experimental climate match only).",
    version="4.0.0"
)

# PRD v4.0 P2-1: Explicit origin allow-list (never '*' with allow_credentials=True)
allowed_origins = [o.strip() for o in settings.ALLOWED_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Session-Id"],
)
app.add_middleware(RateLimitMiddleware, max_requests_per_minute=settings.RATE_LIMIT_PER_MIN)

# Mount Routers
app.include_router(predict.router, prefix="/api/v1", tags=["Prediction"])
app.include_router(field.router, prefix="/api/v1", tags=["Field"])
app.include_router(health.router, prefix="/api/v1", tags=["Health & Crops"])
app.include_router(land.router, prefix="/api/v1", tags=["Land Intelligence & Records"])
app.include_router(v4.router, prefix="/api/v1", tags=["PRD v4.0 Plots, Explain, What-If & Feedback"])
app.include_router(assistant.router, prefix="/api/v1", tags=["Explainable AI Assistant"])

@app.get("/")
async def root():
    return {
        "title": "GeoAgri AI – Global Agricultural Intelligence API",
        "status": "online",
        "docs": "/docs"
    }

if __name__ == "__main__":
    import os
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    reload = os.environ.get("ENV", "development").lower() == "development"
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, reload=reload)
