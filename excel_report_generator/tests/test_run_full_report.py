import pandas as pd
from unittest.mock import patch

from excel_report_generator.core.service.report_service import run_full_report
from excel_report_generator.core.errors.error_code import ErrorCode

def test_run_full_report_success(base_options, numeric_df):
    with patch("excel_report_generator.core.service.report_service.load_data",
               return_value=numeric_df):
        result = run_full_report("ok.xlsx", base_options)

    assert result["success"] is True
    assert result["errors"] == []
    assert result["analysis_completed"] is True

def test_empty_dataframe(base_options):
    with patch(
        "excel_report_generator.core.service.report_service.load_data",
        return_value=pd.DataFrame()
    ):
        result = run_full_report("empty.xlsx", base_options)

    assert result["success"] is False
    assert result["errors"][0]["code"] == ErrorCode.EMPTY_DATAFRAME

def test_no_numeric_columns(base_options, non_numeric_df):
    with patch(
        "excel_report_generator.core.service.report_service.load_data",
        return_value=non_numeric_df
    ):
        result = run_full_report("text.xlsx", base_options)

    assert result["success"] is False
    assert result["errors"][0]["code"] == ErrorCode.NO_NUMERIC_COLUMNS

def test_summary_failure_warning(base_options, numeric_df):
    with patch(
        "excel_report_generator.core.service.report_service.load_data",
        return_value=numeric_df
    ), patch(
        "excel_report_generator.core.service.report_service.generate_summary",
        side_effect=RuntimeError("summary boom")
    ):
        result = run_full_report("warn.xlsx", base_options)

    assert result["success"] is True
    assert any("요약 생성 실패" in w for w in result["warnings"])

def test_graph_failure_warning(base_options, numeric_df):
    with patch(
        "excel_report_generator.core.service.report_service.load_data",
        return_value=numeric_df
    ), patch(
        "excel_report_generator.core.service.report_service.generate_graphs",
        side_effect=RuntimeError("graph error")
    ):
        result = run_full_report("graph_fail.xlsx", base_options)

    assert result["success"] is True
    assert any("그래프" in w for w in result["warnings"])

def test_analysis_crash(base_options, numeric_df):
    with patch(
        "excel_report_generator.core.service.report_service.load_data",
        return_value=numeric_df
    ), patch(
        "excel_report_generator.core.service.report_service.analyze_dataframe",
        side_effect=RuntimeError("analysis crash")
    ):
        result = run_full_report("analysis_fail.xlsx", base_options)

    assert result["success"] is False
    assert result["analysis_completed"] is False


