# Maharashtra Public Health Observatory (MPHO)

A geospatial public-health analytics platform that integrates public healthcare datasets to identify healthcare infrastructure disparities across Maharashtra districts.

---

## Repository Structure

```text
public_health_platform/
├── docs/                     # Project documentation (API specs, schemas, methodologies)
├── scripts/                  # Operational scripts (database seeding, backups)
├── docker/                   # Custom dockerfiles
│   ├── dev/                  # Development Dockerfiles
│   └── prod/                 # Production Dockerfiles
├── database/                 # Raw schemas, sql migrations, and reference lists
├── backend/                  # FastAPI web server, Alembic configuration, and ETL engine
│   ├── alembic/              # Database migration scripts
│   ├── app/                  # FastAPI routes, models, schemas, and services
│   │   ├── api/              # Route controllers
│   │   ├── models/           # SQLAlchemy models
│   │   ├── schemas/          # Pydantic schemas
│   │   ├── services/         # Business logic (scoring, outliers, etc.)
│   │   └── utils/            # Helper utilities
│   ├── etl/                  # Polars ETL pipelines
│   └── tests/                # Pytest suites
├── frontend/                 # Vite + React web application
│   ├── public/               # Static assets
│   └── src/                  # React components, hooks, style layers
│       ├── pages/            # Page components
│       └── components/       # Interface modules
└── tests/                    # Global/E2E test files
```

---

## Local Development Quickstart

### Prerequisites
- Docker & Docker Compose
- Python 3.12+ (if running scripts locally)
- Node.js 20+ (if running frontend dev server locally)

### Configuration Setup
1. Copy the template configuration file:
   ```bash
   cp .env.example .env
   ```
2. Inspect and customize `.env` as needed for your ports/credentials.

### Makefile Shortcuts
Common development tasks can be run using the included `Makefile`:
- `make setup`: Copy environment file and scaffold structure.
- `make clean`: Clean up temp files, caches, and build artifacts.
- `make verify`: Verify directory structure and configuration setup.
- `make test`: Run pytest suite (applicable in future phases).
