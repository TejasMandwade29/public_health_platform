# Maharashtra Public Health Observatory — Engineering Blueprint v1

> [!NOTE]
> This is the **final implementation blueprint** before development begins. Every section includes rationale, tradeoffs, and risk assessment. No code will be written until this plan is approved.

---

## Table of Contents

1. [Repository Structure](#1-repository-structure)
2. [Development Phases](#2-development-phases)
3. [Database Schema](#3-database-schema)
4. [Dataset Acquisition Plan](#4-dataset-acquisition-plan)
5. [ETL Architecture](#5-etl-architecture)
6. [API Specification](#6-api-specification)
7. [Frontend Architecture](#7-frontend-architecture)
8. [GIS Architecture](#8-gis-architecture)
9. [Testing Strategy](#9-testing-strategy)
10. [Deployment Strategy](#10-deployment-strategy)
11. [Security Considerations](#11-security-considerations)
12. [Technical Risks](#12-technical-risks)
13. [Data Risks](#13-data-risks)
14. [Performance Risks](#14-performance-risks)
15. [Engineering Simplifications](#15-engineering-simplifications)
16. [Missing Components](#16-missing-components)
17. [MVP Validation Checklist](#17-mvp-validation-checklist)

---

## 1. Repository Structure

```
public_health_platform/
├── README.md
├── docker-compose.yml
├── .env.example
├── .gitignore
├── Makefile                          # Developer shortcuts (make etl, make test, etc.)
│
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml                # Single Python project config (deps, tools)
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/                 # Migration files
│   │
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                   # FastAPI app factory
│   │   ├── config.py                 # Pydantic Settings
│   │   ├── database.py               # Engine, SessionLocal, get_db
│   │   │
│   │   ├── models/                   # SQLAlchemy + GeoAlchemy2 ORM
│   │   │   ├── __init__.py
│   │   │   ├── district.py
│   │   │   ├── health_metric.py
│   │   │   ├── infrastructure.py
│   │   │   ├── score.py
│   │   │   ├── data_quality.py
│   │   │   └── geo.py
│   │   │
│   │   ├── schemas/                  # Pydantic request/response models
│   │   │   ├── __init__.py
│   │   │   ├── district.py
│   │   │   ├── metric.py
│   │   │   ├── score.py
│   │   │   ├── comparison.py
│   │   │   ├── outlier.py
│   │   │   └── geo.py
│   │   │
│   │   ├── api/                      # Route handlers (thin controllers)
│   │   │   ├── __init__.py
│   │   │   ├── router.py             # Main router aggregation
│   │   │   ├── districts.py
│   │   │   ├── metrics.py
│   │   │   ├── scores.py
│   │   │   ├── comparison.py
│   │   │   ├── outliers.py
│   │   │   ├── geo.py
│   │   │   └── explain.py            # AI explanation endpoints
│   │   │
│   │   ├── services/                 # Business logic layer
│   │   │   ├── __init__.py
│   │   │   ├── scoring.py            # Infrastructure Access Proxy Score
│   │   │   ├── outlier_detection.py
│   │   │   ├── comparison.py
│   │   │   ├── explanation.py        # AI explanation service
│   │   │   └── geo_service.py
│   │   │
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── district_names.py     # Name normalization mappings
│   │       └── constants.py
│   │
│   ├── etl/
│   │   ├── __init__.py
│   │   ├── runner.py                 # CLI entrypoint: python -m etl.runner
│   │   ├── config.py                 # ETL-specific config
│   │   │
│   │   ├── extractors/              # Raw data readers
│   │   │   ├── __init__.py
│   │   │   ├── hmis.py
│   │   │   ├── nfhs.py
│   │   │   ├── rhs.py
│   │   │   ├── census.py
│   │   │   └── geojson_loader.py
│   │   │
│   │   ├── transformers/            # Cleaning, normalization, validation
│   │   │   ├── __init__.py
│   │   │   ├── district_normalizer.py
│   │   │   ├── hmis_transformer.py
│   │   │   ├── nfhs_transformer.py
│   │   │   ├── rhs_transformer.py
│   │   │   ├── census_transformer.py
│   │   │   └── validators.py        # Data quality checks
│   │   │
│   │   ├── loaders/                 # DB writers
│   │   │   ├── __init__.py
│   │   │   └── postgres_loader.py
│   │   │
│   │   └── quality/                 # DQ framework
│   │       ├── __init__.py
│   │       ├── checks.py            # Reusable check definitions
│   │       └── reporter.py          # Quality report generation
│   │
│   ├── data/
│   │   ├── raw/                     # Git-ignored, downloaded source files
│   │   ├── reference/               # Checked-in reference data
│   │   │   ├── maharashtra_districts.json   # Canonical 36 district list
│   │   │   └── district_aliases.json        # Name variant mappings
│   │   └── geo/
│   │       └── maharashtra_districts.geojson
│   │
│   └── tests/
│       ├── __init__.py
│       ├── conftest.py              # Fixtures, test DB setup
│       ├── test_etl/
│       │   ├── test_extractors.py
│       │   ├── test_transformers.py
│       │   ├── test_district_normalizer.py
│       │   └── test_validators.py
│       ├── test_api/
│       │   ├── test_districts.py
│       │   ├── test_scores.py
│       │   ├── test_comparison.py
│       │   ├── test_outliers.py
│       │   └── test_geo.py
│       └── test_services/
│           ├── test_scoring.py
│           └── test_outlier_detection.py
│
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── next.config.js
│   ├── tailwind.config.js
│   ├── tsconfig.json
│   │
│   ├── public/
│   │   └── fonts/
│   │
│   ├── src/
│   │   ├── app/                     # Next.js App Router
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx             # Landing / Dashboard
│   │   │   ├── map/
│   │   │   │   └── page.tsx         # Interactive Map
│   │   │   ├── district/
│   │   │   │   └── [slug]/
│   │   │   │       └── page.tsx     # District Profile
│   │   │   ├── compare/
│   │   │   │   └── page.tsx         # District Comparison
│   │   │   └── outliers/
│   │   │       └── page.tsx         # Outlier Detection
│   │   │
│   │   ├── components/
│   │   │   ├── layout/
│   │   │   │   ├── Header.tsx
│   │   │   │   ├── Sidebar.tsx
│   │   │   │   └── Footer.tsx
│   │   │   ├── map/
│   │   │   │   ├── MaharashtraMap.tsx       # Leaflet choropleth
│   │   │   │   ├── MapControls.tsx
│   │   │   │   ├── MapLegend.tsx
│   │   │   │   └── DistrictTooltip.tsx
│   │   │   ├── district/
│   │   │   │   ├── MetricCard.tsx
│   │   │   │   ├── RankingBadge.tsx
│   │   │   │   ├── ConfidenceBadge.tsx
│   │   │   │   └── ScoreBreakdown.tsx
│   │   │   ├── comparison/
│   │   │   │   ├── ComparisonTable.tsx
│   │   │   │   └── ComparisonChart.tsx
│   │   │   ├── outliers/
│   │   │   │   ├── OutlierCard.tsx
│   │   │   │   └── OutlierScatter.tsx
│   │   │   ├── explain/
│   │   │   │   └── ExplanationPanel.tsx
│   │   │   └── ui/                  # Shared primitives
│   │   │       ├── Card.tsx
│   │   │       ├── Select.tsx
│   │   │       ├── Badge.tsx
│   │   │       ├── Spinner.tsx
│   │   │       └── Skeleton.tsx
│   │   │
│   │   ├── hooks/
│   │   │   ├── useDistricts.ts
│   │   │   ├── useMetrics.ts
│   │   │   ├── useScores.ts
│   │   │   └── useMap.ts
│   │   │
│   │   ├── lib/
│   │   │   ├── api.ts               # Fetch wrapper
│   │   │   ├── constants.ts
│   │   │   └── utils.ts
│   │   │
│   │   └── styles/
│   │       └── globals.css
│   │
│   └── tests/                       # (Optional for MVP — see Testing section)
│
└── docs/
    ├── architecture.md
    ├── data-dictionary.md
    ├── scoring-methodology.md
    └── api-reference.md
```

### Design Decisions

| Decision | Rationale |
|---|---|
| **Monorepo** | Single `docker-compose up` starts everything. No cross-repo coordination for a solo/small-team project. |
| **ETL as a subpackage of backend** | Shares models, DB config, and district normalization code. Avoids duplication. Runs as a separate CLI command, not as an API endpoint. |
| **`data/raw/` is git-ignored** | Raw government files are large and change rarely. Downloaded on demand. `data/reference/` is checked in for reproducibility. |
| **`services/` layer** | Keeps route handlers thin. All scoring, outlier, and comparison logic lives in testable service classes — not tangled into API handlers. |
| **Next.js App Router** | Approved stack. App Router gives us file-based routing, server components, and streaming — all useful for a data dashboard. |

---

## 2. Development Phases

### Phase 1: Foundation (Week 1–2)

**Goal**: Bootable project with database, migrations, and a single working API endpoint.

| Task | Details |
|---|---|
| Docker Compose | PostgreSQL + PostGIS, FastAPI, Next.js dev server |
| Backend skeleton | FastAPI app, config, database connection, health check endpoint |
| Alembic setup | Initial migration infrastructure |
| Frontend skeleton | Next.js + Tailwind scaffolding, layout shell, routing stubs |
| CI basics | Linting (Ruff), type checking (mypy), basic pytest run |

**Exit Criteria**: `docker-compose up` starts all services. `GET /health` returns 200. Frontend renders a shell.

---

### Phase 2: Data Pipeline (Week 3–5)

**Goal**: All four datasets loaded into PostgreSQL with quality tracking.

| Task | Details |
|---|---|
| GeoJSON loader | Load Maharashtra district boundaries into PostGIS |
| District canonical list | 36-district reference file with aliases |
| District name normalizer | Fuzzy + alias matching |
| HMIS extractor + transformer | Parse HMIS Excel/CSV → staging → curated |
| NFHS-5 extractor + transformer | Parse NFHS district fact sheets → staging → curated |
| RHS extractor + transformer | Parse Rural Health Statistics → staging → curated |
| Census extractor + transformer | Parse Census population data → staging → curated |
| Data quality framework | Completeness, range, cross-source consistency checks |
| Quality report generation | Per-source, per-district quality reports |

**Exit Criteria**: `python -m etl.runner --all` loads all data. Quality reports generated. 36 districts present with metrics.

---

### Phase 3: Scoring & Analytics (Week 6–7)

**Goal**: Infrastructure Access Proxy Score computed and stored. Outlier detection functional.

| Task | Details |
|---|---|
| Scoring engine | Compute composite score with transparent weights |
| Confidence adjustment | Adjust scores based on data quality/completeness |
| Ranking & percentile computation | Rank districts, compute percentiles |
| Outlier detection | Statistical detection of infra-outcome mismatches |
| API: scores, rankings, outliers | REST endpoints for all computed analytics |

**Exit Criteria**: All 36 districts scored, ranked, and outliers identified. APIs return correct data.

---

### Phase 4: GIS & Map (Week 8–9)

**Goal**: Interactive choropleth map of Maharashtra with metric selection.

| Task | Details |
|---|---|
| GeoJSON API endpoint | Serve district boundaries with joined metrics |
| Leaflet map component | Choropleth rendering with district boundaries |
| Metric selector | Switch between score, hospital density, bed density, etc. |
| District click → profile navigation | Map click routes to district detail page |
| Map legend & color scale | ColorBrewer-based choropleth legend |

**Exit Criteria**: Map renders 36 districts. Color reflects selected metric. Click navigates to district profile.

---

### Phase 5: Dashboard & Profiles (Week 10–11)

**Goal**: Full district profiles, comparison view, and outlier exploration.

| Task | Details |
|---|---|
| District profile page | Metrics, rankings, percentiles, score breakdown, confidence |
| Comparison page | Side-by-side comparison of 2–5 districts |
| Outlier exploration page | Scatter plot + outlier cards |
| Dashboard landing page | Summary stats, top/bottom districts, key insights |

**Exit Criteria**: All pages render with real data. Comparison and outlier views functional.

---

### Phase 6: AI Explanation Layer (Week 12)

**Goal**: Metric-grounded explanations for rankings and scores.

| Task | Details |
|---|---|
| Explanation service | Template-based explanations using actual metrics |
| LLM integration (optional) | If LLM used: constrained prompt with metric injection, no hallucination |
| Explanation panel component | Collapsible panel on district profile and outlier pages |

**Exit Criteria**: Explanations reference actual data values. No hallucination. No medical advice.

---

### Phase 7: Polish & Deploy (Week 13–14)

**Goal**: Production-ready deployment.

| Task | Details |
|---|---|
| Error handling & edge cases | Missing data states, loading states, empty states |
| Performance optimization | Query optimization, GeoJSON compression, caching headers |
| Documentation | API reference, scoring methodology doc, data dictionary |
| Docker production build | Multi-stage Dockerfiles, production configs |
| Final testing pass | End-to-end smoke tests |

**Exit Criteria**: MVP validation checklist passes. Deployable artifact ready.

---

## 3. Database Schema

### Entity-Relationship Diagram

```mermaid
erDiagram
    districts ||--o{ health_metrics : has
    districts ||--o{ infrastructure : has
    districts ||--|| district_geometries : has
    districts ||--o{ infrastructure_scores : has
    districts ||--o{ data_quality_records : has
    districts ||--o{ outlier_flags : has

    districts {
        int id PK
        varchar district_name UK
        varchar district_slug UK
        varchar state_code
        int census_code
        bigint population
        float area_sq_km
        varchar division
        timestamp created_at
        timestamp updated_at
    }

    district_geometries {
        int id PK
        int district_id FK
        geometry geom "MULTIPOLYGON SRID=4326"
        float centroid_lat
        float centroid_lon
        varchar source
        timestamp loaded_at
    }

    health_metrics {
        int id PK
        int district_id FK
        varchar metric_key
        float metric_value
        varchar unit
        varchar source "hmis|nfhs|rhs|census"
        varchar period "2019-20, 2020-21, etc."
        float confidence
        timestamp loaded_at
    }

    infrastructure {
        int id PK
        int district_id FK
        int sub_centres
        int phcs
        int chcs
        int sub_district_hospitals
        int district_hospitals
        int total_beds
        int doctors
        varchar source
        varchar period
        float confidence
        timestamp loaded_at
    }

    infrastructure_scores {
        int id PK
        int district_id FK
        float composite_score
        float hospital_density_score
        float phc_density_score
        float chc_density_score
        float bed_density_score
        float population_pressure_score
        float confidence_adjustment
        int rank
        float percentile
        varchar methodology_version
        timestamp computed_at
    }

    data_quality_records {
        int id PK
        int district_id FK
        varchar source
        varchar check_name
        varchar check_result "pass|warn|fail"
        varchar details
        float completeness_pct
        timestamp checked_at
    }

    outlier_flags {
        int id PK
        int district_id FK
        varchar outlier_type "good_infra_poor_outcome|poor_infra_good_outcome"
        float infra_score
        float outcome_metric_value
        varchar outcome_metric_key
        float z_score
        varchar explanation
        varchar methodology_version
        timestamp detected_at
    }
```

### Schema Design Decisions

| Decision | Rationale | Tradeoff |
|---|---|---|
| **EAV for `health_metrics`** | Different sources provide different metrics. EAV avoids a 200-column table and allows adding new metrics without migrations. | Queries need `WHERE metric_key = 'x'`. Slightly slower than columnar, but with 36 districts × ~50 metrics = 1800 rows — performance is irrelevant. |
| **Dedicated `infrastructure` table** | Infrastructure metrics are the core scoring inputs. A dedicated, well-typed table makes scoring queries clean and fast. | Some duplication with `health_metrics`. Worth it for clarity. |
| **`confidence` on every data row** | Confidence is a first-class citizen in this system. Tracks data completeness and reliability per-district per-source. | Adds a column to every data table. Trivial storage cost for significant analytical value. |
| **`methodology_version` on scores** | When scoring weights change, old scores remain auditable. | Needs a strategy for when to recompute. Keep simple: recompute all on weight change. |
| **Separate `district_geometries`** | Geometry BLOBs are large (~100KB each). Separating them from the `districts` table means listing districts doesn't load geometry data. | One extra JOIN for map queries. PostGIS GIST index makes this fast. |
| **`data_quality_records`** | Quality checks stored as rows, not just logged. Queryable by district, source, and check type. Powers the confidence badges in the UI. | More storage than just logging. Worth it — quality transparency is a core feature. |

### Indexes

```sql
-- Spatial
CREATE INDEX idx_geometries_geom ON district_geometries USING GIST (geom);

-- Metric lookups
CREATE INDEX idx_health_metrics_district_key ON health_metrics (district_id, metric_key);
CREATE INDEX idx_health_metrics_source ON health_metrics (source);

-- Score rankings
CREATE INDEX idx_scores_rank ON infrastructure_scores (rank);
CREATE INDEX idx_scores_district ON infrastructure_scores (district_id);

-- Quality checks
CREATE INDEX idx_quality_district_source ON data_quality_records (district_id, source);

-- Outliers
CREATE INDEX idx_outliers_type ON outlier_flags (outlier_type);
```

### Migration Strategy

- **Tool**: Alembic (SQLAlchemy's migration tool)
- **Convention**: Each migration is a single logical change, not a kitchen-sink dump
- **Initial migration**: Creates all tables above in one migration (they're interdependent)
- **Subsequent migrations**: One per schema change, auto-generated from model diffs
- **Why Alembic**: It's the standard for SQLAlchemy projects. Flyway and raw SQL migrations would add unnecessary tooling.

---

## 4. Dataset Acquisition Plan

### Source Matrix

| Source | What We Need | Format | Access Method | License | Risk Level |
|---|---|---|---|---|---|
| **HMIS** | District-level service delivery: ANC visits, institutional deliveries, immunization coverage | Excel/CSV | Download from [nrhm-mis.nic.in](https://nrhm-mis.nic.in). Select Maharashtra → District → Standard Reports | Public Government Data | 🟡 Medium — Portal UX changes frequently |
| **NFHS-5** | District-level health outcome indicators: IMR, MMR, nutrition, anemia | PDF fact sheets or CSV compilations | PDF: [rchiips.org/nfhs](http://rchiips.org/nfhs). CSV: [github.com/pratapvardhan/NFHS-5](https://github.com/pratapvardhan/NFHS-5) or [healthnutritionindia.in](https://healthnutritionindia.in) | Public Survey Data | 🟢 Low — Well-archived |
| **Rural Health Statistics** | PHCs, CHCs, Sub-Centres, District Hospitals, beds, doctors | PDF/Excel | Download from [hmis.mohfw.gov.in](https://hmis.mohfw.gov.in) RHS section | Public Government Data | 🟡 Medium — PDF parsing may be needed |
| **Census** | Population, area, urban/rural split per district | CSV/Excel | [data.gov.in](https://data.gov.in) or Census 2011 tables | Public Government Data | 🟢 Low — Stable |
| **GeoJSON** | Maharashtra 36-district boundaries | GeoJSON/Shapefile | [DataMeet](https://datameet.org) or [india-geodata](https://india-geodata.com) | Open License (CC-BY/ODbL) | 🟢 Low — Multiple sources |

### Acquisition Workflow

```
1. Manual download to data/raw/{source}/
2. Verify file integrity (checksum, row counts)
3. Document source URL, download date, and license in data/raw/{source}/README.md
4. Run ETL extractor
```

> [!IMPORTANT]
> **District Name Challenge**: Maharashtra recently renamed three districts:
> - Aurangabad → **Chhatrapati Sambhajinagar**
> - Osmanabad → **Dharashiv**
> - Ahmednagar → **Ahilyanagar**
>
> Older datasets use the old names. The `district_aliases.json` reference file must map both old and new names to canonical IDs. This is a **critical** normalization step.

### MVP Data Strategy

For MVP, we use **static snapshots** of each dataset:
- Download once, check into `data/raw/` (git-ignored) or document exact download steps
- No live API integration — government portals are unreliable
- ETL is idempotent: re-running loads the same data

**Why**: Live scraping of government portals is brittle and out of scope. Static snapshots give us reproducible, testable data.

---

## 5. ETL Architecture

### Pipeline Design

```mermaid
flowchart LR
    subgraph Extract
        A[Raw Files<br/>Excel/CSV/PDF/GeoJSON] --> B[Extractors<br/>Source-specific parsers]
    end

    subgraph Transform
        B --> C[District Normalizer<br/>Name matching + alias resolution]
        C --> D[Source Transformers<br/>Clean, type, validate per-source]
        D --> E[Data Quality Checks<br/>Completeness, ranges, cross-checks]
    end

    subgraph Load
        E --> F[Postgres Loader<br/>Upsert to curated tables]
        E --> G[Quality Report<br/>Store DQ records]
    end

    F --> H[(PostgreSQL + PostGIS)]
    G --> H
```

### Layer Definitions

#### Raw → Staging (Extract)

| Responsibility | Implementation |
|---|---|
| Read source files | Polars `scan_csv`, `read_excel`, custom PDF parser for RHS if needed |
| Minimal transformation | Column renaming to snake_case, basic type casting |
| Preserve source fidelity | No data cleaning at this stage |
| Output | Polars LazyFrame |

**Why Polars**: Approved in tech stack. 5–10x faster than pandas for our transforms. LazyFrame enables efficient chaining without materializing intermediate DataFrames. For 36 districts and ~50 metrics, performance doesn't matter — but the ergonomics and type safety of Polars are still superior to pandas.

#### Staging → Curated (Transform)

| Step | Details |
|---|---|
| **District Name Normalization** | The single hardest ETL problem. Each source uses different spellings, abbreviations, and naming conventions. We build a canonical mapping: `{"Ahmadnagar": "ahmednagar", "Ahilyanagar": "ahmednagar", "Ahmed Nagar": "ahmednagar", ...}`. Fuzzy matching (rapidfuzz) as fallback with manual review threshold. |
| **Metric Standardization** | Normalize units, handle per-lakh vs per-thousand, percentages vs rates |
| **Missing Value Detection** | Track which districts are missing which metrics from which sources |
| **Confidence Computation** | `confidence = (available_fields / expected_fields) * source_reliability_weight` |
| **Validation** | Range checks (no negative populations), consistency checks (PHCs ≤ total facilities), cross-source checks (population within 10% across sources) |

#### Curated → Database (Load)

| Strategy | Details |
|---|---|
| **Upsert pattern** | `INSERT ... ON CONFLICT (district_id, metric_key, source, period) DO UPDATE` |
| **Batch loading** | Polars DataFrame → `to_dicts()` → SQLAlchemy `bulk_insert_mappings` |
| **Transaction per source** | If HMIS loading fails, NFHS data is unaffected |
| **Idempotent** | Running ETL twice produces same result |

### Data Quality Framework

```python
# Conceptual — not implementation code
class DataQualityCheck:
    name: str
    severity: "error" | "warning" | "info"

    def check(self, df: pl.LazyFrame) -> CheckResult:
        ...

# Check catalog:
CHECKS = [
    CompletenessCheck(min_pct=0.8),           # ≥80% of expected districts present
    RangeCheck("population", min=10000),       # No district with <10K population
    UniquenessCheck("district_name"),          # No duplicate districts per source
    CrossSourceConsistency("population", tolerance=0.10),  # Pop within 10% across sources
    NullRateCheck(max_null_pct=0.20),          # No metric >20% null
    ReferentialIntegrity("district_name", canonical_list),  # All names resolve
]
```

### ETL Runner CLI

```bash
# Run all sources
python -m etl.runner --all

# Run specific source
python -m etl.runner --source hmis

# Dry run (validate without loading)
python -m etl.runner --source nfhs --dry-run

# Generate quality report only
python -m etl.runner --quality-report
```

**Why CLI, not API endpoint**: ETL runs once (or rarely). It doesn't belong behind an API. A CLI command is simpler, easier to test, and avoids the question of "what happens if someone hits the ETL endpoint during an API request."

---

## 6. API Specification

### Base URL

```
/api/v1/
```

### Endpoint Catalog

#### Districts

| Method | Path | Description | Response |
|---|---|---|---|
| `GET` | `/districts` | List all 36 districts with summary stats | `District[]` |
| `GET` | `/districts/{slug}` | Full district profile | `DistrictProfile` |

#### Metrics

| Method | Path | Description | Response |
|---|---|---|---|
| `GET` | `/metrics` | List all available metric keys with metadata | `MetricDefinition[]` |
| `GET` | `/metrics/{metric_key}` | All districts' values for one metric | `MetricValues` |

#### Scores

| Method | Path | Description | Response |
|---|---|---|---|
| `GET` | `/scores` | All districts' infrastructure scores, ranked | `Score[]` |
| `GET` | `/scores/{slug}` | Score breakdown for one district | `ScoreBreakdown` |
| `GET` | `/scores/methodology` | Current scoring methodology, weights, version | `Methodology` |

#### Comparison

| Method | Path | Description | Response |
|---|---|---|---|
| `GET` | `/compare?districts=pune,nashik,nandurbar` | Side-by-side comparison | `ComparisonResult` |

#### Outliers

| Method | Path | Description | Response |
|---|---|---|---|
| `GET` | `/outliers` | All detected outliers | `Outlier[]` |
| `GET` | `/outliers/{slug}` | Outlier analysis for one district | `OutlierDetail` |

#### GIS

| Method | Path | Description | Response |
|---|---|---|---|
| `GET` | `/geo/districts` | District boundaries as GeoJSON FeatureCollection | `GeoJSON` |
| `GET` | `/geo/districts?metric={key}` | Boundaries + metric values in properties | `GeoJSON` |

#### Explanation

| Method | Path | Description | Response |
|---|---|---|---|
| `GET` | `/explain/{slug}` | AI-generated explanation for district's ranking | `Explanation` |
| `GET` | `/explain/outlier/{slug}` | Explanation for why district is an outlier | `Explanation` |

#### System

| Method | Path | Description | Response |
|---|---|---|---|
| `GET` | `/health` | Health check | `{"status": "ok"}` |
| `GET` | `/data-quality` | System-wide data quality summary | `QualitySummary` |

### Key Response Shapes

```json
// DistrictProfile
{
  "district": {
    "name": "Nandurbar",
    "slug": "nandurbar",
    "population": 1648295,
    "area_sq_km": 5955,
    "division": "Nashik"
  },
  "infrastructure": {
    "phcs": 47, "chcs": 11, "district_hospitals": 1,
    "total_beds": 890, "doctors": 156
  },
  "score": {
    "composite": 32.4,
    "rank": 34,
    "percentile": 5.6,
    "breakdown": {
      "hospital_density": 18.2,
      "phc_density": 42.1,
      "bed_density": 28.5,
      "population_pressure": 67.3
    },
    "confidence": 0.82,
    "methodology_version": "v1.0"
  },
  "metrics": [
    {"key": "institutional_delivery_pct", "value": 78.2, "source": "nfhs", "confidence": 0.95},
    ...
  ],
  "data_quality": {
    "overall_completeness": 0.85,
    "sources": {"hmis": 0.9, "nfhs": 0.95, "rhs": 0.8, "census": 0.75}
  }
}
```

```json
// Outlier
{
  "district_slug": "nandurbar",
  "district_name": "Nandurbar",
  "outlier_type": "poor_infra_good_outcome",
  "infra_score": 32.4,
  "outcome": {"key": "institutional_delivery_pct", "value": 78.2},
  "z_score": -2.3,
  "explanation": "Nandurbar ranks 34th in infrastructure but achieves above-median institutional delivery rates, suggesting effective utilization of limited resources."
}
```

### API Design Decisions

| Decision | Rationale | Tradeoff |
|---|---|---|
| **All GET, no mutations** | This is a read-only analytics platform. Data enters via ETL, not API. | No CRUD for metrics — acceptable for MVP. |
| **Slug-based lookups** | `/districts/nandurbar` is human-readable and URL-friendly. | Need slug generation and uniqueness guarantee. Trivial for 36 districts. |
| **GeoJSON endpoint returns full FeatureCollection** | 36 district polygons ≈ 2–5 MB. One request, client-side rendering. No tiling needed. | Slightly large payload. Gzip compresses to ~500KB. Acceptable. |
| **No pagination** | 36 districts. Max response is ~50KB (excluding GeoJSON). Pagination is over-engineering. | Won't scale to all-India. Not in scope. |
| **`/api/v1/` prefix** | API versioning from day one. Costs nothing, saves pain later. | Slightly longer URLs. |

---

## 7. Frontend Architecture

### Technology

- **Framework**: Next.js 14+ (App Router)
- **Styling**: Tailwind CSS (approved stack)
- **Map**: Leaflet via `react-leaflet`
- **Charts**: Recharts (lightweight, React-native)
- **Data Fetching**: `fetch()` in Server Components + SWR for client-side interactivity
- **TypeScript**: Strict mode

### Page Architecture

```mermaid
flowchart TD
    A["/ (Dashboard)"] --> B["/map (Interactive Map)"]
    A --> C["/district/[slug] (District Profile)"]
    A --> D["/compare (Comparison)"]
    A --> E["/outliers (Outlier Detection)"]
    C --> F["ExplanationPanel (AI)"]
    E --> F
```

### Data Flow

```
Server Component (RSC)
  └─ fetch() to FastAPI during SSR
       └─ Renders initial HTML with data
            └─ Client Components hydrate for interactivity
                 └─ SWR for client-side updates (metric switching, etc.)
```

**Why this pattern**: Server Components handle the initial data fetch (no loading spinner on first paint). Client Components handle interactivity (map panning, metric switching). This gives us fast initial loads and responsive interactions.

### Component Responsibility Map

| Component | Type | Responsibility |
|---|---|---|
| `MaharashtraMap` | Client | Leaflet map, choropleth rendering, hover effects, click-to-navigate |
| `MetricCard` | Server | Display a single metric with value, unit, confidence badge |
| `ScoreBreakdown` | Client | Interactive bar chart showing score components |
| `ComparisonTable` | Server | Side-by-side metric table for selected districts |
| `ComparisonChart` | Client | Radar or bar chart comparing districts |
| `OutlierScatter` | Client | Scatter plot: infrastructure score vs outcome metric |
| `ExplanationPanel` | Client | Collapsible panel, fetches explanation on demand |

### Frontend Design Decisions

| Decision | Rationale | Tradeoff |
|---|---|---|
| **Leaflet over Mapbox** | Approved stack. Free, no API key. Sufficient for 36-district choropleth. | Less polished than Mapbox GL. Acceptable for portfolio. |
| **Recharts over D3** | Declarative React components. Faster to build. D3 is overkill for bar/radar charts. | Less customizable than raw D3. Fine for MVP. |
| **Server Components for data pages** | SEO-friendly. Fast initial paint. No loading spinners for first visit. | Can't use browser APIs in Server Components. Map must be Client Component. |
| **No state management library** | URL params + SWR handles all state. No Redux/Zustand needed for a read-only dashboard. | If complexity grows, reassess. |
| **Tailwind CSS** | Approved stack. Utility-first is fast for dashboard layouts. | Larger initial learning curve than vanilla CSS. But team already approved it. |

---

## 8. GIS Architecture

### Geometry Storage

```sql
-- PostGIS setup
CREATE EXTENSION IF NOT EXISTS postgis;

-- Geometry column: MULTIPOLYGON, WGS84 (EPSG:4326)
-- Standard for web mapping (Leaflet expects 4326)
ALTER TABLE district_geometries
  ADD COLUMN geom geometry(MultiPolygon, 4326);

CREATE INDEX idx_geom ON district_geometries USING GIST (geom);
```

**Why MULTIPOLYGON**: Some districts have non-contiguous areas (islands, enclaves). MULTIPOLYGON handles this. POLYGON would silently drop parts.

**Why SRID 4326**: Leaflet and all web mapping libraries expect WGS84 (lat/lon). Storing in 4326 avoids runtime reprojection.

### GeoJSON API Flow

```mermaid
sequenceDiagram
    participant Browser
    participant NextJS
    participant FastAPI
    participant PostGIS

    Browser->>NextJS: GET /map
    NextJS->>FastAPI: GET /api/v1/geo/districts?metric=composite_score
    FastAPI->>PostGIS: SELECT ST_AsGeoJSON(geom), score FROM ...
    PostGIS-->>FastAPI: GeoJSON features + metric values
    FastAPI-->>NextJS: FeatureCollection JSON
    NextJS-->>Browser: Rendered page + GeoJSON
    Browser->>Browser: Leaflet renders choropleth
```

### Choropleth Rendering Strategy

```
1. Fetch FeatureCollection once on page load (~2-5MB raw, ~500KB gzipped)
2. Render with L.geoJSON(), styling each feature by metric value
3. Use ColorBrewer sequential palette (e.g., YlOrRd for scores)
4. On metric change: re-style existing features (no re-fetch of geometry)
5. On hover: highlight district, show tooltip with name + value
6. On click: navigate to /district/{slug}
```

**Why no tiling**: 36 polygons is tiny. Vector tiling (Mapbox GL, pg_tileserv) adds complexity for zero performance benefit. Direct GeoJSON rendering is simpler, faster to build, and sufficient.

**Optimization**: Serve GeoJSON with `Cache-Control: max-age=86400` (24h). Geometry doesn't change. Metric values can be fetched separately and joined client-side if we want to avoid re-downloading geometry on metric switch.

### PostGIS Query Patterns

```sql
-- Choropleth: districts with scores, as GeoJSON
SELECT json_build_object(
    'type', 'FeatureCollection',
    'features', json_agg(
        json_build_object(
            'type', 'Feature',
            'properties', json_build_object(
                'name', d.district_name,
                'slug', d.district_slug,
                'score', s.composite_score,
                'rank', s.rank,
                'percentile', s.percentile
            ),
            'geometry', ST_AsGeoJSON(g.geom)::json
        )
    )
) AS geojson
FROM districts d
JOIN district_geometries g ON d.id = g.district_id
LEFT JOIN infrastructure_scores s ON d.id = s.district_id;

-- Centroid for label placement
SELECT d.district_name, ST_Y(ST_Centroid(g.geom)) as lat, ST_X(ST_Centroid(g.geom)) as lon
FROM districts d
JOIN district_geometries g ON d.id = g.district_id;
```

---

## 9. Testing Strategy

### Testing Pyramid

```
                    ┌─────────┐
                    │  E2E    │  ← 2-3 smoke tests (manual or Playwright)
                   ┌┴─────────┴┐
                   │ Integration │  ← API tests with test DB
                  ┌┴─────────────┴┐
                  │   Unit Tests   │  ← Services, transformers, scoring
                 ┌┴─────────────────┴┐
                 │   Data Validation  │  ← ETL quality checks (run during ETL)
                 └───────────────────┘
```

### Unit Tests (Pytest)

| Module | What to Test | Example |
|---|---|---|
| `district_normalizer` | Name matching, alias resolution, fuzzy matching edge cases | `assert normalize("Ahmadnagar") == "ahmednagar"` |
| `scoring.py` | Score computation, weight application, confidence adjustment | `assert score(high_infra_district) > score(low_infra_district)` |
| `outlier_detection.py` | Z-score calculation, outlier classification | `assert detect(good_infra_poor_outcome) == "good_infra_poor_outcome"` |
| Transformers | Column mapping, type conversion, unit normalization | `assert transform_hmis(raw_df).columns == expected_columns` |
| Validators | Range checks, null checks, completeness checks | `assert RangeCheck("pop", min=0).check(negative_df).result == "fail"` |

### Integration Tests (Pytest + Test DB)

| Target | What to Test |
|---|---|
| API endpoints | Correct status codes, response shapes, query parameter handling |
| ETL → DB | Data actually persists correctly, upsert works, constraints hold |
| Scoring → DB | Scores computed from real DB data match expected values |
| GeoJSON endpoint | Returns valid GeoJSON FeatureCollection, properties contain metrics |

```python
# Test DB strategy: use a separate PostgreSQL database with PostGIS
# Created/destroyed per test session via pytest fixtures
# NOT SQLite — PostGIS functions don't exist in SQLite

@pytest.fixture(scope="session")
def test_db():
    """Create test database with PostGIS extension."""
    create_test_database()
    run_migrations()
    yield get_test_session()
    drop_test_database()
```

### Data Validation Tests (Run During ETL)

These are not pytest tests — they're quality checks that run as part of the ETL pipeline and store results in `data_quality_records`.

### What We're NOT Testing in MVP

| Omission | Rationale |
|---|---|
| Frontend unit tests | Next.js component tests add significant setup overhead. Visual correctness is verified manually. Revisit post-MVP. |
| Load testing | 36 districts, single-user to few-user system. Performance testing is not justified. |
| Security penetration testing | Read-only public data. No auth. No sensitive data. |

### Test Commands

```bash
# All tests
make test

# Unit tests only
pytest tests/ -m "not integration"

# Integration tests (requires running DB)
pytest tests/ -m "integration"

# ETL dry run (data validation only)
python -m etl.runner --all --dry-run
```

---

## 10. Deployment Strategy

### Development Environment

```yaml
# docker-compose.yml
services:
  db:
    image: postgis/postgis:16-3.4
    ports: ["5432:5432"]
    environment:
      POSTGRES_DB: health_observatory
      POSTGRES_USER: dev
      POSTGRES_PASSWORD: dev
    volumes:
      - pgdata:/var/lib/postgresql/data

  backend:
    build: ./backend
    ports: ["8000:8000"]
    depends_on: [db]
    volumes:
      - ./backend:/app  # Hot reload
    command: uvicorn app.main:app --host 0.0.0.0 --reload

  frontend:
    build: ./frontend
    ports: ["3000:3000"]
    depends_on: [backend]
    volumes:
      - ./frontend:/app
      - /app/node_modules
    command: npm run dev

volumes:
  pgdata:
```

### Production Deployment

**Target**: Single VM (DigitalOcean, Railway, or similar) or Docker Compose on a VPS.

**Why not Kubernetes**: This is a portfolio project serving 36 districts of static data. K8s is massive over-engineering. A single `docker-compose up -d` on a $10/month VM is sufficient.

```
┌─────────────────────────────────────────────────┐
│                    VPS / VM                      │
│  ┌──────────┐  ┌──────────┐  ┌───────────────┐  │
│  │ Nginx    │→ │ Next.js  │  │ PostgreSQL    │  │
│  │ (reverse │  │ :3000    │  │ + PostGIS     │  │
│  │  proxy)  │→ │ FastAPI  │→ │ :5432         │  │
│  │ :80/443  │  │ :8000    │  │               │  │
│  └──────────┘  └──────────┘  └───────────────┘  │
└─────────────────────────────────────────────────┘
```

### Dockerfiles

**Backend** (multi-stage):
```dockerfile
# Stage 1: Builder
FROM python:3.12-slim AS builder
WORKDIR /app
COPY pyproject.toml .
RUN pip install --no-cache-dir .

# Stage 2: Runtime
FROM python:3.12-slim
COPY --from=builder /usr/local/lib/python3.12 /usr/local/lib/python3.12
COPY --from=builder /usr/local/bin /usr/local/bin
COPY . /app
WORKDIR /app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Frontend** (multi-stage):
```dockerfile
FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json .
RUN npm ci
COPY . .
RUN npm run build

FROM node:20-alpine
WORKDIR /app
COPY --from=builder /app/.next ./.next
COPY --from=builder /app/public ./public
COPY --from=builder /app/package*.json ./
RUN npm ci --production
CMD ["npm", "start"]
```

---

## 11. Security Considerations

| Concern | Mitigation | Priority |
|---|---|---|
| **SQL Injection** | SQLAlchemy ORM with parameterized queries. No raw SQL string concatenation. | 🔴 High |
| **API Rate Limiting** | Not needed for MVP (no auth, public data, low traffic). Add if deployed publicly. | 🟡 Medium |
| **CORS** | Configure FastAPI CORS middleware to allow only the frontend origin. | 🔴 High |
| **Environment Variables** | All secrets (DB credentials) in `.env`, never committed. `.env.example` in repo. | 🔴 High |
| **Dependency Vulnerabilities** | Pin all dependencies. Run `pip audit` / `npm audit` periodically. | 🟡 Medium |
| **No Auth** | Intentional for MVP. This is public data. No user accounts needed. If deploying publicly, consider basic API key for rate limiting. | 🟢 Low |
| **Input Validation** | Pydantic models validate all API inputs. Slug parameters validated against known districts. | 🔴 High |
| **GeoJSON XSS** | GeoJSON properties are server-controlled. No user-generated content in GeoJSON. React escapes by default. | 🟢 Low |

---

## 12. Technical Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| **PostGIS setup complexity** | Medium | High | Use official `postgis/postgis` Docker image. Pre-tested. No manual extension installation. |
| **Leaflet + Next.js SSR conflict** | High | Medium | Leaflet requires `window`. Use dynamic import with `ssr: false` in Next.js. Well-documented pattern. |
| **Polars → PostGIS loading** | Medium | Medium | Polars doesn't have a native PostGIS writer. Use `to_dicts()` → SQLAlchemy. Test early. |
| **Alembic + GeoAlchemy2 migration** | Medium | Medium | GeoAlchemy2 columns need manual migration code (Alembic doesn't auto-detect geometry types well). Write initial migration by hand. |
| **AI explanation quality** | Medium | Low | AI is the last module built. If LLM quality is poor, fall back to template-based explanations. Either way, the system works. |
| **Dependency conflicts** | Low | Medium | Pin all versions. Use `pyproject.toml` with locked dependencies. |

---

## 13. Data Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| **District name mismatches across sources** | 🔴 Near-certain | High | Build comprehensive alias map early. Test with all sources. This is the #1 data engineering challenge. |
| **Missing districts in some sources** | High | Medium | Confidence tracking. UI shows "data unavailable" rather than zeros. Score adjusts for incompleteness. |
| **Stale data** | Medium | Low | Document data vintage in metadata. Show "Data as of: NFHS-5 (2019-21)" in UI. Users understand government data is not real-time. |
| **PDF parsing failures (RHS)** | Medium | Medium | If RHS is only available as PDF: use tabula-py or camelot for table extraction. If too fragile, manually extract the ~36 rows we need into a CSV. |
| **Census 2011 vs 2024 population drift** | High | Medium | Use Census 2011 as baseline. Note in methodology. Population projections are available from the Registrar General — use those if Census 2021 is not available yet. |
| **Inconsistent metric definitions** | Medium | High | Data dictionary (`docs/data-dictionary.md`) documents every metric's definition, source, unit, and caveats. |

> [!WARNING]
> **The renamed districts (Aurangabad → Chhatrapati Sambhajinagar, etc.) are a data integrity landmine.** Some datasets will use old names, some new, some a mix. The district normalizer must handle this correctly or the entire pipeline produces incorrect joins. Build and test this **first**.

---

## 14. Performance Risks

| Concern | Analysis | Action |
|---|---|---|
| **GeoJSON payload size** | 36 districts ≈ 2-5 MB raw. Gzip → ~500KB. | Enable Gzip on FastAPI (via middleware or reverse proxy). Add `Cache-Control` headers. |
| **Database query speed** | Max dataset: 36 districts × 50 metrics × 4 sources = 7,200 rows. Tiny. | No optimization needed. Standard indexes suffice. |
| **Map rendering** | 36 polygons. Leaflet handles thousands. | No concern. |
| **Concurrent users** | Portfolio project. 1-10 concurrent users max. | Synchronous FastAPI with Uvicorn is fine. No need for async, no need for connection pooling beyond defaults. |
| **Cold start** | Docker containers start in seconds. Next.js SSR adds ~200ms per page. | Acceptable. No action needed. |

**Bottom line**: There are no real performance risks for this project at MVP scale. The data volume is tiny. Resist the urge to optimize prematurely.

---

## 15. Engineering Simplifications

These are intentional simplifications to reduce scope without sacrificing core value.

| Simplification | What We Skip | Why It's OK |
|---|---|---|
| **No auth** | No user accounts, no login, no API keys | Public data, portfolio project |
| **No caching layer** | No Redis, no in-memory cache | 36 districts, sub-second queries. Cache-Control headers suffice. |
| **No async FastAPI** | Synchronous endpoints with `def`, not `async def` | Decision already made. Correct for this scale. Avoids async DB driver complexity. |
| **No background jobs** | No Celery, no task queue | ETL runs as CLI. No user-triggered background work. |
| **No pagination** | All endpoints return full results | Max 36 items. Pagination is over-engineering. |
| **No WebSockets** | No real-time updates | Data changes via ETL, not in real-time. |
| **No i18n** | English only | Portfolio audience is English-speaking. Marathi translations are out of scope. |
| **Static GeoJSON** | No dynamic simplification, no tiling | 36 polygons. Direct rendering is sufficient. |
| **Template explanations** | AI explanations can be string templates, not LLM calls | If LLM adds latency or hallucination risk, templates are safer and faster. LLM is optional. |

---

## 16. Missing Components

These are components not mentioned in the project spec but needed for a complete system.

| Component | Necessity | Recommendation |
|---|---|---|
| **Error boundary / fallback UI** | Required | Next.js `error.tsx` and `loading.tsx` for every route segment. Users should never see a blank page. |
| **Data vintage display** | Required | Every metric and score should show its data period (e.g., "NFHS-5, 2019-21"). Users need to know data freshness. |
| **Methodology documentation page** | Required | A public-facing page explaining how scores are computed. This is core to "explainable methodology." |
| **API documentation** | Required | FastAPI auto-generates Swagger UI at `/docs`. Sufficient for MVP. |
| **Health check endpoint** | Required | Already in spec. `GET /health` returns DB connection status. |
| **Logging** | Required | Python `logging` module. Structured logs (JSON format) for production. No ELK stack — just stdout + Docker logs. |
| **Seed data command** | Helpful | `make seed` to load reference data (district list, GeoJSON) without running full ETL. Useful for frontend development. |
| **Data dictionary** | Required | `docs/data-dictionary.md` defining every metric key, unit, source, and caveats. |

---

## 17. MVP Validation Checklist

### Data Pipeline ✓

- [ ] All 4 data sources extracted and loaded
- [ ] 36 districts present in database
- [ ] District names normalized across all sources
- [ ] Data quality checks pass (≥80% completeness)
- [ ] Quality records stored in database
- [ ] ETL is idempotent (re-running produces same results)

### Scoring Engine ✓

- [ ] Infrastructure Access Proxy Score computed for all 36 districts
- [ ] Scores use transparent, documented weights
- [ ] Confidence adjustment applied
- [ ] Rankings and percentiles computed
- [ ] Methodology documented in `docs/scoring-methodology.md`

### GIS ✓

- [ ] Maharashtra district boundaries loaded into PostGIS
- [ ] GeoJSON endpoint returns valid FeatureCollection
- [ ] Choropleth map renders all 36 districts
- [ ] Color scale reflects selected metric
- [ ] District click navigates to profile

### District Profiles ✓

- [ ] Profile page shows all metrics for a district
- [ ] Score breakdown with component scores visible
- [ ] Ranking and percentile displayed
- [ ] Confidence level shown
- [ ] Data source and period metadata visible

### Comparison ✓

- [ ] Can select 2-5 districts for comparison
- [ ] Side-by-side metrics displayed
- [ ] Visual comparison (chart) renders

### Outlier Detection ✓

- [ ] Good infrastructure + poor outcomes detected
- [ ] Poor infrastructure + good outcomes detected
- [ ] Outlier list with explanations rendered
- [ ] Scatter plot visualization works

### AI Explanation ✓

- [ ] Explanations reference actual metric values
- [ ] No hallucination (explanations are grounded in data)
- [ ] No medical advice or policy recommendations
- [ ] Explanation panel renders on district profile

### System ✓

- [ ] `docker-compose up` starts all services
- [ ] `GET /health` returns 200
- [ ] `GET /docs` shows API documentation
- [ ] All pages load without errors
- [ ] Responsive design works on mobile viewports
- [ ] GeoJSON is gzip-compressed
- [ ] No secrets in committed code

---

## Open Questions

> [!IMPORTANT]
> **Q1: AI Explanation Implementation — LLM or Templates?**
> The spec says "AI Explanation Layer." Two options:
> - **Option A: Template-based** — String templates filled with actual metric values. Example: `"{district} ranks {rank}/36. Its low score is driven by low bed density ({beds_per_lakh} vs state median {median})."`  Zero hallucination risk. No API cost. No latency.
> - **Option B: LLM-powered** — Send metrics to an LLM with a constrained prompt. More natural language. Risk of hallucination. Requires API key and cost.
>
> **Recommendation**: Start with templates (Option A). Add LLM as an optional enhancement if templates feel too rigid. This follows the "build AI last" principle.

> [!IMPORTANT]
> **Q2: Scoring Weights — What initial values?**
> The Infrastructure Access Proxy Score needs initial weights for its 5 components. Proposed equal weights as starting point:
> - Hospital Density: 20%
> - PHC Density: 20%
> - CHC Density: 20%
> - Bed Density: 20%
> - Population Pressure: 20%
>
> These can be adjusted later. The UI should show the weights used. Do you agree with equal weights as a starting default?

> [!IMPORTANT]
> **Q3: Census Data — 2011 or Projected?**
> Census 2011 is the last official census. Census 2021 was delayed. Options:
> - **Option A**: Use Census 2011 data as-is, noting the vintage
> - **Option B**: Use Registrar General population projections (2020-2025) for more current estimates
>
> **Recommendation**: Option B if projections are available in a clean format. Otherwise Option A with clear labeling.

> [!NOTE]
> **Q4: Deployment Target**
> The blueprint assumes Docker Compose on a VPS. Alternatives include:
> - Railway (simpler, slightly more expensive)
> - Render (free tier available but limited)
> - DigitalOcean App Platform
>
> This doesn't affect architecture. Just need to know for CI/CD setup. Can decide later.
