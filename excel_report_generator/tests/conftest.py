import pandas as pd
import pytest
from excel_report_generator.core.models.report_optitons import (
    ReportOptions, AnalysisOptions
)

@pytest.fixture
def base_options(tmp_path):
    return ReportOptions(
        output_dir=str(tmp_path),
        analysis=AnalysisOptions(depth="basic"),
    )

@pytest.fixture
def numeric_df():
    return pd.DataFrame({
        "a": [1, 2, 3],
        "b": [4, 5, 6],
    })

@pytest.fixture
def non_numeric_df():
    return pd.DataFrame({
        "a": ["x", "y", "z"],
        "b": ["q", "w", "e"],
    })
