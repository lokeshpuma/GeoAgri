# GeoAgri v4.0 — Viva, Evaluation & Release Readiness Guide

## Problem Statement
> "Explainable, plot-level crop decision support for Karnataka using public data."

## Before & After (P0 Truth Fixes)
| ID | Before | After |
| --- | --- | --- |
| P0-1 | Mismatched RandomForest loaded; faked `N*10`, `P=40`, `K=40` | Disabled; scores only from observed parameters (`rule_based_envelope`) |
| P0-2 | Implausible Kaggle `Crop_yield.csv` (~13 t/ha chickpea/lentil/coffee) | Quarantined in `backend/ml/data/legacy/`; Karnataka validator built |
| P0-3 | Hand-typed overlapping regional multipliers (Karnataka/Rajasthan/Punjab) | Removed; neutral `1.0` prior until district history is ingested |
| P0-4 | `model_card.json` didn't match served model | Explicitly records `served_model`, `beats_baseline: false`, `release_gate: "blocked_below_baseline"` |
| P0-5 | Missing GEE bands & unqueried Sentinel-1 returned constants | Return `None` with no invented telemetry |
| P0-6 | `2 acres 20 guntas` hard-coded to `0.9713 ha` | Exact conversion `1.0117 ha` (test fixed) |
| P0-7 | Upload route decoded PDFs/images as UTF-8; no size/type guard | Raw bytes preserved, 15 MB limit (`413`), allow-list (`415`), `tesseract-ocr` in Dockerfile |
| P0-8 | Shared `default_session` and hard-coded `state="Karnataka"` | Ephemeral isolated sessions; `state=None` unless extracted |
| P0-9 | Chatbot invented sample telemetry & swapped `[lon, lat]` | Fixed ordering; shows `Not available` when no report exists |

## Architecture
```
React + Vite (Vercel) ──JWT──> FastAPI (Render / Cloud Run)
       │                          ├── Geo: GEE, NASA POWER, Open-Meteo
       │                          ├── Engine: Rules + Explainability + What-If
       │                          ├── Assistant: RAG (pgvector) + GeminiClient
       └──> Supabase <────────────┘   (Auth, Postgres, PostGIS, Storage, RLS)
```

## What NOT to Claim
- Do **not** claim 99% accuracy from the legacy Kaggle dataset.
- Do **not** claim 5 trained AI models (the current served engines are rule-based until Phase 2/3 validated models beat baselines).
- Do **not** claim global accuracy (Karnataka focus; outside Karnataka is experimental climate match only).
- Do **not** claim legal land-record verification.

## External Items Required Before Final Public Release
1. Ingest official Karnataka datasets (`data.gov.in` / UPAg / ICRISAT / Agmarknet / CACP / UAS PoP) into `backend/ml/data/karnataka/clean/`.
2. Provision Supabase project, run `supabase/migrations/0001_initial_schema.sql`, and execute `supabase/tests/rls_verification.sql`.
3. Add `GEE_*`, `SUPABASE_*`, and `GEMINI_API_KEY` env vars on Render (and `VITE_SUPABASE_*` on Vercel).
4. Hand-label 200+ Karnataka land-class points, run 20-plot KVK expert review, and run 5+ real user usability tests.

## Disclaimer
Decision support only. Not a legal land record, survey, or a substitute for advice from a local agriculture officer.
