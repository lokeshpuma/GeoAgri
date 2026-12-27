# GeoAgri Data Dictionary (PRD v4.0 §4)

## Scope
**Karnataka first** (all 31 districts, 25 core crops). Regions outside Karnataka are labelled **"Experimental: climate match only"**.

## Canonical Units
| Metric | Unit | Period |
| --- | --- | --- |
| Yield | `t/ha` | Per stated crop season (`kharif`, `rabi`, `zaid`, `annual`, `perennial`) |
| Rainfall | `mm/period` | Must declare whether seasonal or annual |
| Mandi Price & MSP | `INR/quintal` | Daily / marketing year |
| Cost of Cultivation | `INR/ha` | Per crop season |

## Pipeline Layout
- `backend/ml/data/karnataka/raw/` — unchanged external downloads
- `backend/ml/data/karnataka/clean/` — validated tables in canonical units
- `backend/ml/data/karnataka/features/` — model/engine features built from `clean/`
- `backend/ml/data/legacy/` — quarantined Kaggle-style CSVs (never loaded by app)

## Official Sources to Ingest
| Dataset | Source | Target Clean File | Status |
| --- | --- | --- | --- |
| District Area/Production/Yield | data.gov.in / UPAg / ICRISAT DLD | `clean/district_yields.csv` | Pending external download |
| Daily Mandi Prices | Agmarknet (`data.gov.in`) | `clean/mandi_prices.csv` | Pending external download |
| Minimum Support Prices | Govt MSP notifications | `clean/msp_notifications.csv` | Pending external download |
| Cost of Cultivation | CACP / DES cost studies | `clean/cost_of_cultivation.csv` | Pending external download |
| Package of Practices | UAS Bengaluru / UAS Dharwad / ICAR-KVK | `clean/package_of_practices.json` | Pending external download |

## Provenance Manifest (Required for Every Dataset)
Every ingested file writes `<file>.manifest.json` with:
- `source_url`
- `licence`
- `retrieved_at` (UTC ISO-8601)
- `checksum` (SHA-256)
- `row_count`

## Validation Rules (`validate_data.py`)
1. `crop_master.json`: >=25 crops, Kannada & scientific names, valid `yield_bounds_t_ha`, canonical units, 31 Karnataka districts.
2. `district_yields.csv`: columns `district,crop_id,season,year,yield_t_ha,unit`; rejects unknown district/crop, wrong unit, duplicate key, yield outside bounds.
3. `mandi_prices.csv`: columns `district,crop_id,date,modal_price,unit`; rejects unknown district/crop, wrong unit, duplicate key, non-positive price.
