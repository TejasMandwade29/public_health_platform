from etl.config import DatasetConfig, ColumnMapping, SourceType, MetricCategory

DEMOGRAPHICS_COLUMN_MAPPINGS = [
    ColumnMapping(
        source_column="population",
        metric_key="demographic_population_total_count",
        unit="count",
        category=MetricCategory.DEMOGRAPHIC,
        nullable=False,
    )
]

demographics_config = DatasetConfig(
    dataset_name="census",
    source_type=SourceType.CSV,
    district_column="district_name",
    year_column="year",
    year_range=(2010, 2030),
    column_mappings=DEMOGRAPHICS_COLUMN_MAPPINGS,
    required_columns=["district_name", "population"],
    completeness_threshold=100.0,  # Demographics must have 100% district reporting
    description="Demographics Ingestion Pipeline for population denominators",
)
