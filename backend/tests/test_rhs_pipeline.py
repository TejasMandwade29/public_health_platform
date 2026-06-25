import pytest
import polars as pl
from etl.config.rhs_config import rhs_config
from etl.pipelines.rhs import RHSPipeline

@pytest.fixture
def sample_raw_rhs():
    return pl.DataFrame({
        "District": ["Pune", "Satara", "Thane"],
        "Year": [2023, 2023, 2023],
        "infra_phc_count": [100, 50, 80],
        "infra_chc_count": [20, 10, 15],
        "unrelated_column": ["ignore", "this", "column"]
    })

def test_rhs_transform_unpivots_correctly(sample_raw_rhs):
    pipeline = RHSPipeline(config=rhs_config, file_path="dummy.csv", year=2023)
    transformed = pipeline.transform(sample_raw_rhs)
    
    assert len(transformed) == 6  # 3 districts * 2 metrics
    assert "metric_name" in transformed.columns
    assert "value" in transformed.columns
    assert "district_name" in transformed.columns
    
    metrics_present = transformed["metric_name"].to_list()
    assert "infra_phc_count" in metrics_present
    assert "infra_chc_count" in metrics_present

def test_rhs_transform_drops_nulls():
    df = pl.DataFrame({
        "District": ["Pune", "Satara"],
        "Year": [2023, 2023],
        "infra_phc_count": [100, None]
    })
    pipeline = RHSPipeline(config=rhs_config, file_path="dummy.csv", year=2023)
    transformed = pipeline.transform(df)
    
    assert len(transformed) == 1
    assert transformed["district_name"][0] == "Pune"
    assert transformed["value"][0] == 100
