# analysis/correlation_filter.py
import numpy as np
import pandas as pd
from typing import List, Dict
from excel_report_generator.core.heatmap.heatmap_filter import filter_correlations,upper_triangle_only

def extract_significant_correlations(
    df: pd.DataFrame,
    numeric_cols: List[str],
    threshold: float,
    max_cols: int = 12,
) -> List[Dict[str, float]]:
    if len(numeric_cols) < 2:
        return []

    corr = df[numeric_cols].corr()
    # 컬럼 축소 (히트맵과 동일)
    corr = filter_correlations(corr, threshold)

    corr = upper_triangle_only(corr)
    results = []
    for x in corr.columns:
        for y in corr.index:
            value = corr.loc[y, x]
            if pd.notna(value):
                results.append({
                    "x": y,
                    "y": x,
                    "corr": value,
                })

    return results
