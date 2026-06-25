# Cumulative Project Walkthrough — Maharashtra Public Health Observatory

This document provides a cumulative walkthrough of the implemented features, database schemas, migrations, test results, and sample outputs from Task 3 through Task 8.

---


## 1. ER Diagram

```mermaid
erDiagram
    districts ||--o{ health_metrics : "has many"
    districts ||--o{ district_scores : "has many"
    districts ||--o{ outlier_flags : "has many"
    dataset_metadata ||--o{ health_metrics : "describes"

    districts {
        int id PK
        varchar district_name UK "Canonical name"
        varchar district_code UK "Census code"
        varchar state_name "'Maharashtra'"
        int population "Census population"
        float area_sq_km "Geographic area"
        geometry geom "MultiPolygon SRID 4326"
        timestamptz created_at
        timestamptz updated_at
    }

    health_metrics {
        int id PK
        int district_id FK
        varchar metric_name "e.g. phc_count"
        float metric_value "nullable if missing"
        varchar unit "count, percent, per_lakh"
        varchar source "hmis, nfhs5, rhs, census"
        int year "Reporting year"
        float confidence_score "0.0-1.0"
        timestamptz created_at
    }

    dataset_metadata {
        varchar source PK "hmis, nfhs5, rhs, census"
        int year PK "Base year"
        varchar reporting_period "Original period e.g. 2023-24"
        varchar dataset_version "Version info"
        varchar source_file "Ingested file path/name"
        timestamptz ingestion_timestamp "Loading time"
    }

    district_scores {
        int id PK
        int district_id FK
        int year
        float service_delivery_index "0-100"
        float infrastructure_index "0-100"
        float composite_score "0-100"
        int composite_rank "1-36"
        int service_delivery_rank "1-36"
        int infrastructure_rank "1-36"
        jsonb component_scores "Detailed JSON"
        float confidence_score "0.0-1.0"
        varchar methodology_version
        timestamptz computed_at
    }

    outlier_flags {
        int id PK
        int district_id FK
        int year
        varchar outlier_type "constrained enum"
        varchar severity "low-critical"
        varchar triggering_index "e.g. service_delivery_index"
        float index_value
        float deviation_score "Modified Z-Score"
        float confidence_score
        text explanation
        varchar methodology_version
        timestamptz detected_at
    }

    data_quality_log {
        int id PK
        varchar dataset "hmis, nfhs5, rhs, census"
        varchar district_name "nullable"
        varchar issue_type "e.g. missing_value"
        varchar severity "info, warning, error"
        text details
        float completeness_pct "0-100"
        timestamptz created_at
    }

    etl_runs {
        int id PK
        varchar dataset "e.g. hmis"
        int year
        varchar file_name
        varchar status "running, success, failed"
        int rows_extracted
        int rows_loaded
        timestamptz started_at
        timestamptz completed_at
        text error_message
    }
```

> [!NOTE]
> `data_quality_log` intentionally has no FK to `districts`. It records issues discovered *during* ETL — including districts whose names haven't been resolved yet or dataset-wide problems that aren't district-specific.

---

## 2. Database Schema — Table by Table

---

### Table: `districts`

| Aspect | Detail |
|---|---|
| **Why it exists** | Master reference for Maharashtra's 36 districts. Every analytics table references this. |
| **Why it's needed** | Single source of truth for district identity, spatial boundaries, and basic demographics. |

| Field | Type | Nullable | Constraint | Purpose |
|---|---|---|---|---|
| `id` | `INTEGER` | No | PK, auto-increment | Surrogate key |
| `district_name` | `VARCHAR(100)` | No | UNIQUE | Canonical name after normalization |
| `district_code` | `VARCHAR(10)` | No | UNIQUE | Census code / short identifier |
| `state_name` | `VARCHAR(50)` | No | DEFAULT 'Maharashtra' | Scope marker (always Maharashtra) |
| `population` | `INTEGER` | Yes | — | Populated by Census ETL |
| `area_sq_km` | `FLOAT` | Yes | — | Geographic area |
| `geom` | `geometry(MultiPolygon, 4326)` | Yes | — | District boundary polygon |
| `created_at` | `TIMESTAMPTZ` | No | DEFAULT now() | Row creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | No | DEFAULT now() | Last update timestamp |

**Risks**: District name normalization is the #1 data engineering challenge. Names differ across sources (Ahmednagar vs Ahilyanagar vs Ahmed Nagar).

---

### Table: `health_metrics`

| Aspect | Detail |
|---|---|
| **Why it exists** | Flexible storage for dozens of different health indicators from 4+ data sources. |
| **Why it's needed** | EAV pattern avoids a 200-column wide table and allows new metrics without migrations. |

| Field | Type | Nullable | Constraint | Purpose |
|---|---|---|---|---|
| `id` | `INTEGER` | No | PK | Surrogate key |
| `district_id` | `INTEGER` | No | FK → districts.id (CASCADE) | District reference |
| `metric_name` | `VARCHAR(100)` | No | — | Machine-readable key |
| `metric_value` | `FLOAT` | Yes | — | NULL means data missing |
| `unit` | `VARCHAR(50)` | Yes | — | Measurement unit |
| `source` | `VARCHAR(50)` | No | — | Data provenance |
| `year` | `INTEGER` | No | CHECK 2000–2100 | Reporting period |
| `confidence_score` | `FLOAT` | Yes | CHECK 0.0–1.0 | Data reliability |
| `created_at` | `TIMESTAMPTZ` | No | DEFAULT now() | Load timestamp |

**Unique**: `(district_id, metric_name, source, year)` — prevents duplicate ETL loads.

**Risks**: metric_name must follow a strict naming convention or the API will have inconsistent keys. Document in data dictionary.

---

### Table: `dataset_metadata`

| Aspect | Detail |
|---|---|
| **Why it exists** | Dimension table to store temporal information, source, version, file reference, and ingestion audit metadata. |
| **Why it's needed** | Decouples reporting period strings (e.g. '2023-24') from individual metric rows to keep the fact table lean and avoid update anomalies. |

| Field | Type | Nullable | Constraint | Purpose |
|---|---|---|---|---|
| `source` | `VARCHAR(50)` | No | PK | Data source identifier (e.g. 'hmis', 'nfhs5') |
| `year` | `INTEGER` | No | PK | Base reporting year (e.g. 2023) |
| `reporting_period` | `VARCHAR(50)` | No | — | Original period string (e.g. '2023-24') |
| `dataset_version` | `VARCHAR(50)` | Yes | — | Ingested version tracking identifier |
| `source_file` | `VARCHAR(255)` | Yes | — | Ingested file name or location path |
| `ingestion_timestamp`| `TIMESTAMPTZ` | No | DEFAULT now() | Loading timestamp |

**Unique**: `(source, year)` primary key.

---

### Table: `district_scores`

| Aspect | Detail |
|---|---|
| **Why it exists** | Stores the core analytical output — the Service Delivery, Infrastructure, and Composite Scores. |
| **Why it's needed** | Pre-computed scores enable instant dashboard queries. Sub-scores enable transparency. |

| Field | Type | Nullable | Constraint | Purpose |
|---|---|---|---|---|
| `id` | `INTEGER` | No | PK | Surrogate key |
| `district_id` | `INTEGER` | No | FK → districts.id (CASCADE) | District reference |
| `year` | `INTEGER` | No | CHECK 2000-2100 | Score period |
| `service_delivery_index` | `FLOAT` | Yes | CHECK 0.0–100.0 | Computed Service Delivery Index |
| `infrastructure_index` | `FLOAT` | Yes | CHECK 0.0–100.0 | Computed Infrastructure Index |
| `composite_score` | `FLOAT` | Yes | CHECK 0.0–100.0 | Overall composite health score |
| `composite_rank` | `INTEGER` | Yes | CHECK 1–36 | Rank among districts |
| `service_delivery_rank` | `INTEGER` | Yes | CHECK 1–36 | Rank for SDI |
| `infrastructure_rank` | `INTEGER` | Yes | CHECK 1–36 | Rank for Infrastructure |
| `component_scores` | `JSONB` | Yes | — | Detailed JSON representation of sub-scores |
| `confidence_score` | `FLOAT` | Yes | CHECK 0.0–1.0 | Adjusted for data completeness |
| `methodology_version` | `VARCHAR(20)` | No | — | Audit trail for formula changes |
| `computed_at` | `TIMESTAMPTZ` | No | DEFAULT now() | Computation timestamp |

**Unique**: `(district_id, year, methodology_version)` — one score per method per year.

**Risks**: When weights change, old scores must not be silently overwritten. The methodology_version + unique constraint prevents this.

---

### Table: `outlier_flags`

| Aspect | Detail |
|---|---|
| **Why it exists** | Records districts where infrastructure level doesn't match health outcomes, or anomalous reporting behavior is detected. |
| **Why it's needed** | Pre-computed outlier flags enable fast exploration. Storing deviations and explanations avoids recomputation. |

| Field | Type | Nullable | Constraint | Purpose |
|---|---|---|---|---|
| `id` | `INTEGER` | No | PK | Surrogate key |
| `district_id` | `INTEGER` | No | FK → districts.id (CASCADE) | District reference |
| `year` | `INTEGER` | No | — | Reporting year for the anomaly |
| `outlier_type` | `VARCHAR(50)` | No | CHECK IN (4 values) | Classification |
| `severity` | `VARCHAR(20)` | No | CHECK IN (6 values) | Impact level |
| `triggering_index` | `VARCHAR(50)` | No | — | The index that triggered the flag |
| `index_value` | `FLOAT` | No | — | Actual value of the index |
| `deviation_score` | `FLOAT` | No | — | Statistical deviation (Modified Z-Score) |
| `confidence_score` | `FLOAT` | No | — | Data quality confidence |
| `explanation` | `TEXT` | Yes | — | Human-readable narrative |
| `methodology_version` | `VARCHAR(20)` | No | DEFAULT 'v1.0' | Algorithm version |
| `detected_at` | `TIMESTAMPTZ` | No | DEFAULT now() | Detection timestamp |

**Risks**: Outlier detection is sensitive to the threshold chosen. The deviation_score column preserves the raw statistic so thresholds can be adjusted without re-running detection.

---

### Table: `data_quality_log`

| Aspect | Detail |
|---|---|
| **Why it exists** | Audit trail for every ETL validation check — the foundation for "data quality is a first-class citizen." |
| **Why it's needed** | Drives confidence badges in UI, the /data-quality endpoint, and trust in the platform's outputs. |

| Field | Type | Nullable | Constraint | Purpose |
|---|---|---|---|---|
| `id` | `INTEGER` | No | PK | Surrogate key |
| `dataset` | `VARCHAR(50)` | No | — | Source being validated |
| `district_name` | `VARCHAR(100)` | Yes | — | NULL for dataset-wide issues |
| `issue_type` | `VARCHAR(100)` | No | — | Check identifier |
| `severity` | `VARCHAR(20)` | No | CHECK IN (3 values) | Triage level |
| `details` | `TEXT` | Yes | — | Description |
| `completeness_pct` | `FLOAT` | Yes | CHECK 0.0–100.0 | Field presence percentage |
| `created_at` | `TIMESTAMPTZ` | No | DEFAULT now() | Log timestamp |

**Risks**: Log volume could grow large if ETL runs frequently with verbose checks. Not a concern for MVP (runs once or rarely).

---

## 3. Index Strategy

| Index | Table | Type | Columns | Why |
|---|---|---|---|---|
| `idx_districts_geom` | districts | **GIST** | `geom` | Spatial queries (ST_Contains, ST_Intersects) for map API. GIST is the only index type that supports geometry operations. |
| `idx_health_metrics_district_metric` | health_metrics | btree | `district_id, metric_name` | Most common query: "all metrics for district X". Composite index covers both the FK join and the metric filter. |
| `idx_health_metrics_source` | health_metrics | btree | `source` | Filter by data source ("show all HMIS data"). Used in data quality dashboards. |
| `idx_scores_rank` | district_scores | btree | `composite_rank`, `service_delivery_rank` | Dashboard "top 5 / bottom 5" queries: `ORDER BY composite_rank LIMIT 5`. |
| `idx_scores_district` | district_scores | btree | `district_id` | District profile page: fetch score by district FK. |
| `idx_outliers_type` | outlier_flags | btree | `outlier_type` | Outlier exploration page: filter by "good_infra_poor_outcome" or "poor_infra_good_outcome". |
| `idx_outliers_district` | outlier_flags | btree | `district_id` | District profile: show outlier flags for a specific district. |
| `idx_dq_dataset_district` | data_quality_log | btree | `dataset, district_name` | Quality dashboard: "show all issues for HMIS in Pune". |
| `idx_dq_severity` | data_quality_log | btree | `severity` | Error triage: `WHERE severity = 'error'`. |

---

## 4. Files Created

| File | Purpose |
|---|---|
| [config.py](file:///c:/public_health_platform/backend/app/config.py) | Pydantic Settings — reads `.env`, constructs database URL |
| [database.py](file:///c:/public_health_platform/backend/app/database.py) | SQLAlchemy engine, session factory, `get_db()` dependency |
| [models/base.py](file:///c:/public_health_platform/backend/app/models/base.py) | DeclarativeBase — avoids circular imports |
| [models/district.py](file:///c:/public_health_platform/backend/app/models/district.py) | District ORM with inline PostGIS geometry |
| [models/health_metric.py](file:///c:/public_health_platform/backend/app/models/health_metric.py) | EAV health metrics with uniqueness + range constraints |
| [models/dataset_metadata.py](file:///c:/public_health_platform/backend/app/models/dataset_metadata.py) | **[NEW]** Dataset metadata table containing reporting periods, versions, and source files |
| [models/infrastructure_score.py](file:///c:/public_health_platform/backend/app/models/infrastructure_score.py) | Composite score with sub-components and methodology versioning |
| [models/outlier_flag.py](file:///c:/public_health_platform/backend/app/models/outlier_flag.py) | Infrastructure-outcome mismatch flags |
| [models/data_quality_log.py](file:///c:/public_health_platform/backend/app/models/data_quality_log.py) | ETL validation audit trail |
| [models/__init__.py](file:///c:/public_health_platform/backend/app/models/__init__.py) | Re-exports all models for clean imports |
| [pipelines/dataful_hmis.py](file:///c:/public_health_platform/backend/etl/pipelines/dataful_hmis.py) | **[NEW]** Dataful HMIS Ingestion Pipeline |
| [alembic.ini](file:///c:/public_health_platform/backend/alembic.ini) | Alembic config — blank URL, set dynamically |
| [alembic/env.py](file:///c:/public_health_platform/backend/alembic/env.py) | Migration runner — loads Settings, imports models |
| [alembic/script.py.mako](file:///c:/public_health_platform/backend/alembic/script.py.mako) | Migration file template |
| [alembic/versions/0001_initial_schema.py](file:///c:/public_health_platform/backend/alembic/versions/0001_initial_schema.py) | **Hand-written** initial migration with all 5 tables |
| [alembic/versions/92ab7c4ed07c_create_dataset_metadata_table.py](file:///c:/public_health_platform/backend/alembic/versions/92ab7c4ed07c_create_dataset_metadata_table.py) | **[NEW]** Database migration for the `dataset_metadata` table |
| [requirements.txt](file:///c:/public_health_platform/backend/requirements.txt) | Pinned Python dependencies |

---

## 5. Migration Workflow

### Why Hand-Written Migrations

Alembic's autogenerate has three blind spots that affect this project:

1. **Geometry columns**: `geometry(MultiPolygon, 4326)` is a PostGIS-specific type. Autogenerate renders it through GeoAlchemy2's type mapping, which can produce incorrect DDL depending on the library version.
2. **GIST indexes**: Autogenerate creates standard btree indexes. Spatial indexes require `USING GIST` syntax that must be written as raw SQL via `op.execute()`.
3. **Extension creation**: `CREATE EXTENSION IF NOT EXISTS postgis` must run before any geometry column is defined. Autogenerate has no concept of extensions.

### Commands

```bash
# Apply all pending migrations (from inside the backend container)
docker compose exec backend alembic upgrade head

# Check current migration state
docker compose exec backend alembic current

# Roll back the last migration
docker compose exec backend alembic downgrade -1

# Roll back to clean slate
docker compose exec backend alembic downgrade base

# Generate offline SQL (for DBA review, no DB connection needed)
docker compose exec backend alembic upgrade head --sql
```

### Creating Future Migrations

```bash
# Create a new empty migration (hand-write the content)
docker compose exec backend alembic revision -m "add_new_table"

# Edit the generated file in backend/alembic/versions/
# Write upgrade() and downgrade() by hand
```

---

## 6. Data Integrity Rules

| Rule | Implementation | Enforced By |
|---|---|---|
| Unique district names | `UNIQUE` constraint on `districts.district_name` | Database |
| Unique district codes | `UNIQUE` constraint on `districts.district_code` | Database |
| No duplicate metrics | `UNIQUE(district_id, metric_name, source, year)` | Database |
| No duplicate scores | `UNIQUE(district_id, year, methodology_version)` | Database |
| Valid confidence | `CHECK(confidence_score >= 0.0 AND <= 1.0)` | Database |
| Valid year range | `CHECK(year >= 2000 AND year <= 2100)` | Database |
| Valid score range | `CHECK(score >= 0.0 AND score <= 100.0)` | Database |
| Valid rank range | `CHECK(rank >= 1 AND rank <= 36)` | Database |
| Valid outlier types | `CHECK(outlier_type IN (...))` | Database |
| Valid severity levels | `CHECK(severity IN (...))` | Database |
| Cascade deletes | `ON DELETE CASCADE` on all FK columns | Database |
| Geometry type safety | `geometry(MultiPolygon, 4326)` typed column | PostGIS |

---

## 7. Acceptance Criteria

| Check | Verification Command | Expected Result |
|---|---|---|
| PostGIS enabled | `SELECT postgis_full_version();` | Returns version string |
| Migration runs | `alembic upgrade head` | Exits with no errors |
| Migration state | `alembic current` | Shows revision `0001` (head) |
| `districts` exists | `\dt districts` | Table listed |
| `health_metrics` exists | `\dt health_metrics` | Table listed |
| `infrastructure_scores` exists | `\dt infrastructure_scores` | Table listed |
| `outlier_flags` exists | `\dt outlier_flags` | Table listed |
| `data_quality_log` exists | `\dt data_quality_log` | Table listed |
| Spatial index exists | `\di idx_districts_geom` | GIST index listed |
| Geometry column typed | `SELECT type, srid FROM geometry_columns WHERE f_table_name='districts';` | `MULTIPOLYGON`, `4326` |
| Constraints active | `SELECT conname FROM pg_constraint WHERE conrelid='health_metrics'::regclass;` | Shows all CHECK and UNIQUE constraints |
| Downgrade works | `alembic downgrade base` then `alembic upgrade head` | Round-trips cleanly |

---

## 8. Data Dictionary & Metric Naming Standards

We have defined the canonical metric naming standard and established the `docs/data-dictionary.md` file before starting any ETL pipeline work.

### Standardized Metric Key Structure
Metric keys in `health_metrics.metric_name` now follow:
`[category]_[indicator_name]_[unit_suffix]`

Examples:
- `demographic_population_total_count`
- `infra_phc_count`
- `density_hospital_per_lakh`
- `delivery_full_immunization_pct`
- `outcome_infant_mortality_rate`

### District Name Normalization
We listed the 36 official districts and defined explicit mapping patterns for historical names and common typos:
- `Ahmednagar` / `Ahmed Nagar` / `Ahmadnagar` $\rightarrow$ `Ahilyanagar`
- `Aurangabad` $\rightarrow$ `Chhatrapati Sambhajinagar`
- `Osmanabad` $\rightarrow$ `Dharashiv`
- Spelling fixes for `Buldhana`, `Gondia`, `Nashik`, `Beed`.

---

## 9. FastAPI Foundation

We have successfully scaffolded the FastAPI application foundation under `backend/app` adhering to the required project directory structure:

- **Configuration Layer**: `app/core/config.py` loads settings dynamically via Pydantic Settings, parsing `.env` parameters with validation constraints.
- **Constants Definition**: `app/core/constants.py` encapsulates system metadata like application name, version (`0.1.0`), and API prefixes.
- **Database Connection**: `app/db/session.py` defines the synchronous SQLAlchemy `engine`, `SessionLocal`, and `get_db` generator.
- **Structured Logging Integration**: `app/core/logging.py` implements a custom logger and `LoggingMiddleware` which tracks incoming HTTP requests, process duration (ms), client IPs, and status codes. For production envs, logging outputs in a standardized JSON format.
- **API Versioning Architecture**: Versioned endpoints under `app/api/routers/` coordinate through `api_v1.py` and are loaded under `/api/v1`.
- **System Endpoints**: 
  - `GET /api/v1/health` checks app and database connectivity.
  - `GET /api/v1/version` exposes system details.
- **Test Suite**: Structured testing files under `tests/` leverage a smart database-reachability check. When the database is offline/unreachable (e.g., local development on host without active Docker compose), database-dependent tests are skipped automatically (`s`), whereas independent routes such as `/version` continue to run and pass successfully (`.`).

---

## 10. ETL Foundation

We have successfully implemented the ETL pipeline foundation framework under `backend/etl`. The code leverages a structured **Raw → Staging → Curated → Database** lifecycle pattern.

### Completed Components
* **Dataset Config Engine**: Modelled under [config/\_\_init\_\_.py](file:///c:/public_health_platform/backend/etl/config/__init__.py) using frozen dataclasses to drive declarative column mappings, value limits, and thresholds.
* **Three-Tier District Normalizer**: Encapsulated under [normalizers/\_\_init\_\_.py](file:///c:/public_health_platform/backend/etl/normalizers/__init__.py). Matches names using strict, alias table (e.g. `Ahmednagar` $\rightarrow$ `Ahilyanagar`), or fuzzy ratios.
* **Validation Engine**: Composable validators implemented in [validators/\_\_init\_\_.py](file:///c:/public_health_platform/backend/etl/validators/__init__.py) for checking required columns, nulls, range limits, year spans, duplicates, and unknown districts.
* **Confidence Scoring Model**: Deductive penalty model in [quality/\_\_init\_\_.py](file:///c:/public_health_platform/backend/etl/quality/__init__.py) that assigns `HIGH`, `MEDIUM`, or `LOW` quality badges.
* **Structured Run Logger**: Context manager in [utils/\_\_init\_\_.py](file:///c:/public_health_platform/backend/etl/utils/__init__.py) measuring runtime, rows extracted/loaded, and errors.
* **Base execution pipeline & Loaders**: Integrated via [pipelines/\_\_init\_\_.py](file:///c:/public_health_platform/backend/etl/pipelines/__init__.py) and [loaders/\_\_init\_\_.py](file:///c:/public_health_platform/backend/etl/loaders/__init__.py).

### Verification
* Running `pytest backend/tests/test_normalizer.py backend/tests/test_etl_framework.py` executes 23 unit tests verifying all normalizer matches, quality calculations, and validation rules, resulting in 100% pass rates.


---

## 11. Task 6B — HMIS Ingestion Pipeline

We have successfully designed, implemented, and verified the ingestion pipeline for the Health Management Information System (HMIS) dataset, incorporating all approved design decisions.

### Completed Components

* **ETL Run Metadata tracking (`etl_runs` table)**:
  - Created the [etl_run.py](file:///c:/public_health_platform/backend/app/models/etl_run.py) SQLAlchemy model to track pipeline run state (`status` of `'running'`, `'success'`, `'failed'`), target dataset name, reporting year, processed file name, count of rows extracted, count of rows loaded, started/completed timestamps, and detailed error tracebacks for failed executions.
  - Generated and ran an Alembic database migration (`740d5771a7a5`) to add the `etl_runs` table and indexes to the database.

* **Metric Registry Validation**:
  - Implemented the `CANONICAL_METRIC_REGISTRY` mapping set and `MetricRegistryValidator` in [validators/\_\_init\_\_.py](file:///c:/public_health_platform/backend/etl/validators/__init__.py).
  - Configured the pipeline to hard-fail (raise a `ValueError` that stops execution and gets logged as `'failed'` in `etl_runs`) when an unknown metric key is encountered, strictly enforcing that all ingested metrics are explicitly declared in the data dictionary.

* **HMIS Ingestion Config (`hmis_config.py`)**:
  - Scaffolded [hmis_config.py](file:///c:/public_health_platform/backend/etl/config/hmis_config.py), defining column mappings to rename verbose HMIS Excel headers (e.g. `1.1 Number of Pregnant women registered for ANC`) to concise canonical metric names (e.g. `anc_registered`), including value bounds.

* **HMIS Ingestion Pipeline (`hmis.py`)**:
  - Implemented the `HMISPipeline` class in [hmis.py](file:///c:/public_health_platform/backend/etl/pipelines/hmis.py).
  - **`extract()`**: Skips the first 6 merged header rows to parse Row 7 as headers, correctly mapping descriptions to columns.
  - **`transform()`**: Renames columns to metric keys, filters out code header rows (Row 8) and `State Total` summary rows, unpivots wide columns to long format EAV metrics, cleans string values, and drops `NULL` rows to prevent target database bloat.
  - **`curate()`**: Normalizes district names, runs `MetricRegistryValidator` to check for unmapped metrics, and calculates data quality confidence scores.
  - **`load()`**: Resolves district names to IDs via DB lookup, builds EAV database models, and inserts records.
  - **`run()`**: Overridden to wrap pipeline execution in database transactional logging using the `etl_runs` table.

* **Testing Suite**:
  - Implemented [test_hmis_pipeline.py](file:///c:/public_health_platform/backend/tests/test_hmis_pipeline.py) covering successful ingestion, district name mapping, EAV NULL dropping, total row filtering, db execution logs, and strict validation failure.
  - Prevented database deadlock issues in testing by instantiating clean connection sessions and introducing pre-test database truncations.

### Verification

* Executing the command `docker exec -e PYTHONPATH=. mpho_backend pytest` runs all 29 tests (including the 2 new integration tests for the HMIS pipeline), achieving a **100% pass rate** in under 3 seconds:
  ```text
  tests/test_database.py .                                                 [  3%]
  tests/test_etl_framework.py .........                                    [ 34%]
  tests/test_health.py .                                                   [ 37%]
  tests/test_hmis_pipeline.py ..                                           [ 44%]
  tests/test_normalizer.py ...............                                 [ 96%]
  tests/test_version.py .                                                  [100%]
  ======================== 29 passed, 5 warnings in 2.33s ========================
  ```

---

## 12. Task 7 — Composite Infrastructure Scoring Engine (Layer 1: HMIS Service Delivery Index)

We have successfully designed, implemented, and verified Layer 1 of the Composite Infrastructure Scoring Engine (the HMIS Service Delivery Index), incorporating all approved design decisions including the statistically defensible re-normalized weights & confidence penalty strategy (Option B) for missing data.

### 12.1 Files Created, Modified, and Deleted

| Action | File | Purpose |
|---|---|---|
| **[DELETE]** | `backend/app/models/infrastructure_score.py` | Removed the old stub infrastructure score model. |
| **[NEW]** | [district_score.py](file:///c:/public_health_platform/backend/app/models/district_score.py) | Created the `DistrictScore` SQLAlchemy model containing composite, infrastructure, and service delivery indices and ranks, as well as a PostgreSQL JSONB column for component scores. |
| **[NEW]** | [sdi_calculator.py](file:///c:/public_health_platform/backend/app/scoring/sdi_calculator.py) | Created `SDICalculator` which calculates the SDI score for a district using the re-normalized weights and confidence penalty (Option B) algorithm. |
| **[NEW]** | [ranker.py](file:///c:/public_health_platform/backend/app/scoring/ranker.py) | Created `RankingEngine` which orchestrates scores for all districts, applies dense ranking, handles data exclusion, and commits results to the database. |
| **[NEW]** | [run_scoring.py](file:///c:/public_health_platform/backend/scripts/run_scoring.py) | CLI runner script to execute the scoring engine for a given year and methodology. |
| **[NEW]** | [generate_sample_hmis_data.py](file:///c:/public_health_platform/backend/scripts/generate_sample_hmis_data.py) | Programmatic utility to generate realistic 2023-24 HMIS Excel data with intentional missingness for testing. |
| **[NEW]** | [test_scoring_engine.py](file:///c:/public_health_platform/backend/tests/test_scoring_engine.py) | Pytest suite covering perfect data, re-normalization, confidence penalty, dense ranking, non-reporting, and data persistence. |
| **[MODIFY]** | [__init__.py](file:///c:/public_health_platform/backend/app/models/__init__.py) | Updated models exports to include `DistrictScore` and exclude `InfrastructureScore`. |
| **[MODIFY]** | [base.py](file:///c:/public_health_platform/backend/app/db/base.py) | Updated base imports to include `DistrictScore` and exclude `InfrastructureScore`. |

### 12.2 Alembic Schema Migration

We replaced the empty `infrastructure_scores` stub table with the flexible `district_scores` table via migration `bcb63216c658`.

* **Upgrade**: Drops `infrastructure_scores` and creates `district_scores` with proper unique constraints (`uq_district_score_year_version`), checks (e.g. `ck_sdi_range`), index mappings on district and ranks, and JSONB structure.
* **Downgrade**: Drops `district_scores` and restores `infrastructure_scores` to ensure clean rollbacks.
* **Downgrade/Upgrade Round-trip**: Tested and verified as fully reversible.

### 12.3 Automated Test Results

We ran the expanded pytest suite including the 5 new unit tests covering the scoring engine. All **34 tests** passed:

```text
tests/test_database.py .                                                 [  2%]
tests/test_etl_framework.py .........                                    [ 29%]
tests/test_health.py .                                                   [ 32%]
tests/test_hmis_pipeline.py ..                                           [ 38%]
tests/test_normalizer.py ...............                                 [ 82%]
tests/test_scoring_engine.py .....                                       [ 97%]
tests/test_version.py .                                                  [100%]
======================== 34 passed, 5 warnings in 3.80s ========================
```

### 12.4 Sample District Rankings (HMIS 2023-24)

After loading sample HMIS data for 2023-24, we executed the ranking engine for year `2023` under methodology `sdi_v1.0`. Here are the calculated results queried directly from the `district_scores` table:

| Rank | District Name | SDI Score | Confidence Score | Details / Note |
|---|---|---|---|---|
| 1 | Dhule | 89.16 | 100.0% | Tied for Rank 1 |
| 1 | Satara | 89.16 | 100.0% | Tied for Rank 1 |
| 2 | Dharashiv | 87.61 | 100.0% | Dense Rank follows tie |
| 3 | Sangli | 87.61 | 100.0% | |
| 4 | Gondia | 86.24 | 100.0% | |
| 5 | Palghar | 86.18 | 100.0% | |
| 6 | Yavatmal | 86.13 | 100.0% | |
| 7 | Chhatrapati Sambhajinagar | 86.07 | 100.0% | Tied for Rank 7 |
| 7 | Ratnagiri | 86.07 | 100.0% | Tied for Rank 7 |
| 8 | Nagpur | 86.01 | 100.0% | |
| 9 | Gadchiroli | 84.70 | 100.0% | |
| 10 | Nashik | 84.64 | 100.0% | |
| 11 | Jalna | 84.58 | 100.0% | Tied for Rank 11 |
| 11 | Washim | 84.58 | 100.0% | Tied for Rank 11 |
| 12 | Raigad | 84.52 | 100.0% | |
| 13 | Mumbai Suburban | 84.46 | 100.0% | |
| 14 | Nandurbar | 83.10 | 100.0% | |
| 15 | Jalgaon | 83.04 | 100.0% | Tied for Rank 15 |
| 15 | Wardha | 83.04 | 100.0% | Tied for Rank 15 |
| 16 | Pune | 82.98 | 100.0% | |
| 17 | Mumbai City | 82.91 | 100.0% | |
| 18 | Nanded | 81.55 | 100.0% | |
| 19 | Hingoli | 81.49 | 100.0% | Tied for Rank 19 |
| 19 | Thane | 81.49 | 100.0% | Tied for Rank 19 |
| 20 | Parbhani | 81.43 | 100.0% | |
| 21 | Bhandara | 81.43 | 100.0% | |
| 22 | Latur | 81.37 | 100.0% | |
| 23 | Solapur | 79.95 | 100.0% | |
| 24 | Beed | 79.88 | 100.0% | |
| 25 | Kolhapur | 79.83 | 100.0% | |
| 26 | Sindhudurg | 78.40 | 100.0% | |
| 27 | Akola | 76.79 | 100.0% | |
| 28 | Ahilyanagar | 75.25 | 100.0% | |
| 29 | Buldhana | 72.00 | 33.3% | 1/3 metrics reported. Base SDI = 80.0. Multiplier: 0.85 + 0.15 * 0.333 = 0.90. Final Score = 72.0. |
| 30 | Amravati | 68.88 | 66.7% | 2/3 metrics reported. Base SDI = 72.5. Multiplier: 0.85 + 0.15 * 0.667 = 0.95. Final Score = 68.88. |
| *Excl* | Chandrapur | N/A | 0.0% | Excluded from rankings (0/3 metrics reported). |

---

## 13. Task 8 — Outlier Detection Engine

We have successfully designed, implemented, and verified the Outlier Detection Engine for the Maharashtra Public Health Observatory, which automatically identifies and explains anomalous district performance and data reporting issues.

### 13.1 Files Created and Modified

* **[NEW]** [outlier_detector.py](file:///c:/public_health_platform/backend/app/scoring/outlier_detector.py): The core statistical engine that calculates Modified Z-Scores, applies thresholds, runs confidence-based gating, and generates plain-English explanation narratives.
* **[NEW]** [outliers.py](file:///c:/public_health_platform/backend/app/api/routers/outliers.py): API router exposing `GET /api/v1/outliers` to query and filter detected outliers by year, type, severity, and triggering index.
* **[NEW]** [test_outlier_detector.py](file:///c:/public_health_platform/backend/tests/test_outlier_detector.py): Unit tests verifying Modified Z-Score calculations, fallback logic for zero MAD, confidence gating, explanation narrative templating, and DB persistence.
* **[MODIFY]** [outlier_flag.py](file:///c:/public_health_platform/backend/app/models/outlier_flag.py): Refactored database model to support dynamic univariate and multivariate outlier flags (adding year, triggering index, index value, deviation, and confidence).
* **[MODIFY]** [ranker.py](file:///c:/public_health_platform/backend/app/scoring/ranker.py): Updated the scoring pipeline execution to automatically trigger outlier detection and persist flags after ranks are computed and committed.
* **[MODIFY]** [api_v1.py](file:///c:/public_health_platform/backend/app/api/routers/api_v1.py): Registered the new outliers API router under the `/api/v1` namespace.
* **[MODIFY]** [run_scoring.py](file:///c:/public_health_platform/backend/scripts/run_scoring.py): Enhanced the scoring CLI to display a summary table of detected outliers and data anomalies.

### 13.2 Alembic Migration Name

We executed migration `a366213f6589_refactor_outlier_flags.py` successfully inside the database. It dropped the old empty bivariate schema and created the updated index-agnostic table with appropriate check constraints.

### 13.3 Final `outlier_flags` Schema

| Column | Type | Nullable | Constraints / Notes |
|---|---|---|---|
| `id` | `INTEGER` | No | PK, Auto-increment |
| `district_id` | `INTEGER` | No | FK → `districts.id` (ON DELETE CASCADE) |
| `year` | `INTEGER` | No | Reporting Year |
| `outlier_type` | `VARCHAR(50)` | No | `CHECK IN ('performance_positive', 'performance_negative', 'data_anomaly', 'structural_mismatch')` |
| `severity` | `VARCHAR(20)` | No | `CHECK IN ('low', 'medium', 'high', 'critical', 'moderate', 'severe')` |
| `triggering_index` | `VARCHAR(50)` | No | Name of the index (e.g., `'service_delivery_index'`) |
| `index_value` | `FLOAT` | No | Value of the index at detection |
| `deviation_score` | `FLOAT` | No | Modified Z-Score value |
| `confidence_score` | `FLOAT` | No | Ingestion/reporting completeness score |
| `explanation` | `TEXT` | Yes | Algorithmic plain-English explanation |
| `methodology_version` | `VARCHAR(20)` | No | Default: `'v1.0'` |
| `detected_at` | `TIMESTAMPTZ` | No | Server default: `now()` |

### 13.4 Mathematical Formula Used

We implemented the **Modified Z-Score** formula for outlier detection to handle small cohort sizes ($N=36$) and protect the median against skew from extreme values:

$$M_i = \frac{0.6745 \times (X_i - \text{Median})}{\text{MAD}}$$

Where:
* $\text{Median} = \text{median}(X)$
* $\text{MAD} = \text{median}(|X_i - \text{Median}|)$ (Median Absolute Deviation)
* **Zero-MAD Fallback:** In the case where $> 50\%$ of values are identical (resulting in $\text{MAD} = 0$), the formula falls back to dividing by the **Mean Absolute Deviation (MeanAD)** of the dataset. If MeanAD is also 0, all deviations are set to `0.0`.

### 13.5 Final Thresholds Used

For a 36-district cohort, standard outlier bounds ($>3.5$) are too conservative. We adjusted thresholds for high signal-to-noise ratio:
* **Moderate Outlier:** $|Modified Z| > 2.0$ (Expect ~1-2 districts)
* **Severe Outlier:** $|Modified Z| > 2.5$ (Expect ~0-1 districts)

### 13.6 Confidence Handling Logic

We use data reporting confidence as a gatekeeper:
* If `confidence_score` $\ge 0.80$ (i.e. $\ge 80\%$ complete reporting): The district is classified as a genuine performance outlier (`performance_positive` or `performance_negative`).
* If `confidence_score` $< 0.80$: The district is flagged as a `data_anomaly` (reporting artifact) rather than validated performance.

### 13.7 API Endpoint List

* `GET /api/v1/outliers` — Retrieves all outlier flags. Supports filtering via query parameters:
  * `year` (integer)
  * `outlier_type` (string)
  * `severity` (string)
  * `triggering_index` (string)

### 13.8 Example API JSON Response

```json
[
  {
    "id": 9,
    "district_id": 2,
    "district_name": "Akola",
    "year": 2023,
    "outlier_type": "performance_negative",
    "severity": "severe",
    "triggering_index": "service_delivery_index",
    "index_value": 40.0,
    "deviation_score": -9.988858247422693,
    "confidence_score": 1.0,
    "explanation": "Akola is flagged as a severe negative performance outlier. Its Service Delivery Index of 40.00 is critically low, deviating -9.99 standardized units below the state median. This performance is validated by a high data reporting confidence of 100.0%.",
    "detected_at": "2026-06-23T05:41:23.622607Z"
  }
]
```

### 13.9 Automated Test Results

All **37 tests** in the test suite passed successfully inside the docker environment:

```text
tests/test_database.py .                                                 [  2%]
tests/test_etl_framework.py .........                                    [ 27%]
tests/test_health.py .                                                   [ 29%]
tests/test_hmis_pipeline.py ..                                           [ 35%]
tests/test_normalizer.py ...............                                 [ 75%]
tests/test_outlier_detector.py ...                                       [ 83%]
tests/test_scoring_engine.py .....                                       [ 97%]
tests/test_version.py .                                                  [100%]
======================== 37 passed, 6 warnings in 2.99s ========================
```

### 13.10 Design Changes Made During Implementation
* Changed Pydantic schemas slightly to return standard descriptive CamelCase schemas directly representing the fields needed for the dashboard.
* Fallback logic for `MAD == 0` was implemented using the Mean Absolute Deviation rather than dividing by zero or raising exceptions.

