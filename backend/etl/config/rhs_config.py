from etl.config import DatasetConfig, ColumnMapping, SourceType, MetricCategory

RHS_COLUMN_MAPPINGS = [
    ColumnMapping("infra_sub_center_count", "infra_sub_center_count", "count", MetricCategory.INFRA, min_value=0),
    ColumnMapping("infra_phc_count", "infra_phc_count", "count", MetricCategory.INFRA, min_value=0),
    ColumnMapping("infra_chc_count", "infra_chc_count", "count", MetricCategory.INFRA, min_value=0),
    ColumnMapping("infra_sub_district_hospital_count", "infra_sub_district_hospital_count", "count", MetricCategory.INFRA, min_value=0),
    ColumnMapping("infra_district_hospital_count", "infra_district_hospital_count", "count", MetricCategory.INFRA, min_value=0),
    ColumnMapping("infra_public_bed_count", "infra_public_bed_count", "count", MetricCategory.INFRA, min_value=0),
    ColumnMapping("infra_doctor_phc_count", "infra_doctor_phc_count", "count", MetricCategory.INFRA, min_value=0),
    ColumnMapping("infra_specialist_chc_count", "infra_specialist_chc_count", "count", MetricCategory.INFRA, min_value=0),
]

rhs_config = DatasetConfig(
    dataset_name="rhs",
    source_type=SourceType.CSV,
    district_column="District",
    year_column="Year",
    year_range=(2020, 2030),
    column_mappings=RHS_COLUMN_MAPPINGS,
    required_columns=["District"],
    completeness_threshold=90.0,
    description="Rural Health Statistics (RHS) physical and human resource infrastructure data."
)
