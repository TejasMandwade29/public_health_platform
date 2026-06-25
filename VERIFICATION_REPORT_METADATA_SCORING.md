# Verification Report: Metadata Normalization & Scoring Recomputation

This report documents the verification of the database schema normalization, metadata population, and recomputations for the Maharashtra Public Health Observatory.

---

## 1. Schema Changes Applied

We successfully implemented the normalized design:
- Created the `DatasetMetadata` SQLAlchemy model class in [dataset_metadata.py](file:///c:/public_health_platform/backend/app/models/dataset_metadata.py).
- Registered the new model in models [__init__.py](file:///c:/public_health_platform/backend/app/models/__init__.py) and DB [base.py](file:///c:/public_health_platform/backend/app/db/base.py).
- Removed the redundant `reporting_period` column from `health_metrics` in [health_metric.py](file:///c:/public_health_platform/backend/app/models/health_metric.py).
- Generated and executed a clean Alembic migration (`92ab7c4ed07c_create_dataset_metadata_table.py`) that creates the `dataset_metadata` table and alters `health_metrics`.

---

## 2. Ingestion Pipeline Execution (`DatafulHMISPipeline`)

We executed the `DatafulHMISPipeline` using the run script inside the Docker container:
```bash
docker compose exec -e PYTHONPATH=. backend python scripts/run_hmis_pipeline.py
```

### Ingestion Metrics
- **Source File:** `Dataful_HMIS_Maharashtra_2023_24.csv`
- **Dataset:** `hmis`
- **Year:** `2023`
- **Raw Rows Extracted:** `360`
- **Staged Rows:** `352`
- **Curated Rows:** `352`
- **Loaded Rows:** `352`
- **ETL Status:** `success` (logged under ETL run ID 43)

---

## 3. Verification of Metadata Population

 We verified the population of the `dataset_metadata` table by querying PostgreSQL.

### Query Output
```sql
SELECT source, year, reporting_period, dataset_version, source_file, ingestion_timestamp 
FROM dataset_metadata;
```

```text
source=hmis
year=2023
period=2023-24
version=1.0
file=Dataful_HMIS_Maharashtra_2023_24.csv
timestamp=2026-06-23 07:04:11.819367+00:00
```
This confirms that `dataset_version`, `source_file`, and `ingestion_timestamp` are correctly stored.

---

## 4. Verification of SDI Recomputation & Rankings

We ran the Composite Health Scoring Engine:
```bash
docker compose exec -e PYTHONPATH=. backend python scripts/run_scoring.py
```
The engine successfully recomputed ranks across all 36 districts based on the newly loaded EAV fact metrics.

### Top 10 Districts (HMIS 2023)
| Rank | District Name | SDI Score | Confidence Score |
|---|---|---|---|
| 1 | Dhule | 89.16 | 100.0% |
| 1 | Satara | 89.16 | 100.0% |
| 2 | Dharashiv | 87.61 | 100.0% |
| 3 | Sangli | 87.61 | 100.0% |
| 4 | Gondia | 86.24 | 100.0% |
| 5 | Palghar | 86.18 | 100.0% |
| 6 | Yavatmal | 86.13 | 100.0% |
| 7 | Chhatrapati Sambhajinagar | 86.07 | 100.0% |
| 7 | Ratnagiri | 86.07 | 100.0% |
| 8 | Nagpur | 86.01 | 100.0% |

---

## 5. Verification of Outlier Recomputation

Following scoring, the outlier engine was automatically executed. 

### Detected Outliers
- **District:** Buldhana
- **Outlier Type:** `data_anomaly`
- **Severity:** `severe`
- **Triggering Index:** `service_delivery_index`
- **Index Value:** `59.71` (Median = `82.98`)
- **Deviation Score (M-Z):** `-2.65`
- **Confidence Score:** `66.7%`
- **Explanation:** 
  > Buldhana is flagged as a severe data anomaly. Its Service Delivery Index of 59.71 is low, deviating -2.65 standardized units below the state median. This is flagged as a data anomaly rather than verified performance because the reporting completeness is low (66.7%).

This proves the confidence gating logic is working correctly: since Buldhana's reporting completeness (66.7%) is below the `0.80` threshold, it is flagged as a `data_anomaly` rather than a `performance_negative` outlier.

---

## 6. Code Integrity and Test Suite

We executed the backend test suite:
```bash
docker compose exec -e PYTHONPATH=. backend pytest
```
All **37 tests** passed successfully, verifying that the database schema changes did not introduce regression.
