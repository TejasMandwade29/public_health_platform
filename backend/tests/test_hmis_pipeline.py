import os
from pathlib import Path
import pytest
import xlsxwriter
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.district import District
from app.models.etl_run import EtlRun
from app.models.health_metric import HealthMetric
from etl.config.hmis_config import hmis_config
from etl.pipelines.hmis import HMISPipeline


def create_mock_hmis_excel(file_path: str, include_unknown_metric: bool = False) -> None:
    workbook = xlsxwriter.Workbook(file_path)
    worksheet = workbook.add_worksheet("Report")

    # Write metadata headers (rows 0 to 5)
    worksheet.write(0, 0, "HMIS Itemwise Monthly/Annual Report")
    worksheet.write(1, 0, "State: Maharashtra")
    worksheet.write(2, 0, "Reporting Period: April 2023 - March 2024")
    worksheet.write(3, 0, "")
    worksheet.write(4, 0, "Maternal & Child Health")
    worksheet.write(5, 0, "ANC & Immunization Services")

    # Column headers at row 7 (index 6) - the verbose names
    headers = [
        "District",
        "1.1 Number of Pregnant women registered for ANC",
        "1.2.1 Out of total ANC registered, number registered within first trimester",
        "3.1.1 Total Institutional Deliveries",
        "4.1.1 Infants given BCG",
        "5.1.1 Sterilisation Male",
    ]

    if include_unknown_metric:
        headers.append("9.9.9 Invalid Unknown Metric Name Column")

    for col_idx, header in enumerate(headers):
        worksheet.write(6, col_idx, header)

    # Write row 8 (index 7) - data codes (like item numbers)
    codes = ["", "1.1", "1.2.1", "3.1.1", "4.1.1", "5.1.1"]
    if include_unknown_metric:
        codes.append("9.9.9")
    for col_idx, code in enumerate(codes):
        worksheet.write(7, col_idx, code)

    # Write data rows (Row 9 onwards, index 8+)
    data = [
        ["Ahmadnagar", 12000, 10000, 9500, 9000, 150],  # normal data, alias district
        ["Aurangabad", 8500, None, 7500, 7200, 100],   # test null/blank cell handling, alias district
        ["Pune", 25000, 22000, 21000, 20000, 300],      # normal data
        ["Osmanabad", 5000, 4500, 4200, 4000, 50],      # normal data, alias district
        ["Maharashtra Total", 50500, 36500, 42200, 40200, 600],  # state total row to be ignored
    ]

    for row_idx, row_data in enumerate(data, start=8):
        row = list(row_data)
        if include_unknown_metric:
            row.append(999)  # add value for the invalid column so it is not dropped as null
            
        for col_idx, val in enumerate(row):
            if val is not None:
                worksheet.write(row_idx, col_idx, val)
            else:
                worksheet.write_blank(row_idx, col_idx, "")

    workbook.close()


def test_hmis_pipeline_success(tmp_path: Path) -> None:
    db = SessionLocal()
    try:
        # Clear tables before test
        db.query(HealthMetric).delete()
        db.query(EtlRun).delete()
        db.commit()

        # 1. Create mock Excel workbook
        mock_file = tmp_path / "mock_hmis.xlsx"
        create_mock_hmis_excel(str(mock_file))

        # 2. Run the pipeline
        pipeline = HMISPipeline(config=hmis_config, file_path=str(mock_file), year=2023)
        pipeline.run()

        # 3. Verify Ahmadnagar was normalized to Ahilyanagar and loaded
        ahilyanagar = db.query(District).filter_by(district_name="Ahilyanagar").one()
        metrics = db.query(HealthMetric).filter_by(district_id=ahilyanagar.id, year=2023, source="hmis").all()
        assert len(metrics) > 0

        anc_reg = db.query(HealthMetric).filter_by(district_id=ahilyanagar.id, metric_name="anc_registered").one()
        assert anc_reg.metric_value == 12000.0
        assert anc_reg.confidence_score == 0.95  # alias lookup match has 0.95 confidence

        # 4. Verify Aurangabad was normalized to Chhatrapati Sambhajinagar
        sambhajinagar = db.query(District).filter_by(district_name="Chhatrapati Sambhajinagar").one()
        metrics_s = db.query(HealthMetric).filter_by(district_id=sambhajinagar.id, year=2023, source="hmis").all()
        # It should have 4 metrics, not 5, because the second trimester ANC was None (blank cell) and should be dropped.
        assert len(metrics_s) == 4

        # Verify that the null value was dropped and is not present in EAV
        null_metric = db.query(HealthMetric).filter_by(
            district_id=sambhajinagar.id, metric_name="anc_registered_first_trimester"
        ).first()
        assert null_metric is None

        # 5. Verify state total row was dropped
        state_total_metrics = db.query(HealthMetric).filter_by(source="hmis").join(District).filter(District.district_name.like("%Total%")).all()
        assert len(state_total_metrics) == 0

        # 6. Verify etl_runs logs
        etl_run = db.query(EtlRun).filter_by(dataset="hmis", year=2023).order_by(EtlRun.id.desc()).first()
        assert etl_run is not None
        assert etl_run.status == "success"
        assert etl_run.rows_extracted == 6  # 6 rows read (the codes row + 5 data rows)
        assert etl_run.rows_loaded > 0
        assert etl_run.completed_at is not None
        assert etl_run.error_message is None
    finally:
        db.query(HealthMetric).delete()
        db.query(EtlRun).delete()
        db.commit()
        db.close()


def test_hmis_pipeline_hard_fail_unknown_metric(tmp_path: Path) -> None:
    db = SessionLocal()
    try:
        # Clear tables before test
        db.query(HealthMetric).delete()
        db.query(EtlRun).delete()
        db.commit()

        # 1. Create mock Excel workbook with unknown metric
        mock_file = tmp_path / "mock_hmis_invalid.xlsx"
        create_mock_hmis_excel(str(mock_file), include_unknown_metric=True)

        # 2. Mock adding mapping to configuration to trigger unpivoted metric discovery
        from etl.config import ColumnMapping, MetricCategory
        original_mappings = list(hmis_config.column_mappings)

        hmis_config.column_mappings.append(
            ColumnMapping(
                source_column="9.9.9 Invalid Unknown Metric Name Column",
                metric_key="invalid_unknown_metric_key",
                unit="count",
                category=MetricCategory.DELIVERY,
                nullable=True,
            )
        )

        try:
            pipeline = HMISPipeline(config=hmis_config, file_path=str(mock_file), year=2023)
            
            # Should raise ValueError and hard-fail
            with pytest.raises(ValueError) as exc_info:
                pipeline.run()

            assert "Pipeline validation failed" in str(exc_info.value)
            assert "invalid_unknown_metric_key" in str(exc_info.value)

            # 3. Verify etl_runs logs recorded the failure
            etl_run = db.query(EtlRun).filter_by(dataset="hmis", year=2023, status="failed").order_by(EtlRun.id.desc()).first()
            assert etl_run is not None
            assert etl_run.error_message is not None
            assert "Pipeline validation failed" in etl_run.error_message
        finally:
            # Restore mappings
            hmis_config.column_mappings = original_mappings
    finally:
        db.query(HealthMetric).delete()
        db.query(EtlRun).delete()
        db.commit()
        db.close()
