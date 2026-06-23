"""
ETL Foundation Package — Maharashtra Public Health Observatory.

Architecture: Raw → Staging → Curated → Database

All dataset pipelines (HMIS, NFHS-5, RHS, Census) inherit from
the base pipeline class and use shared validators, normalizers,
and quality engines defined in this package.
"""
