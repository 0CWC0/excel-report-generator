# analysis/distribution_summary.py
import pandas as pd
from typing import Dict, Any

def summarize_distribution(series: pd.Series) -> Dict[str, Any]:
    s = series.dropna()
    n = len(s)

    if n == 0:
        return {}

    mean = s.mean()
    median = s.median()
    std = s.std()
    min_v = s.min()
    max_v = s.max()

    skew_ratio = (
        abs(mean - median) / (abs(mean) + 1e-9)
        if mean != 0 else 0
    )

    cv = (
        std / abs(mean)
        if mean != 0 and std is not None else 0
    )

    return {
        "n": n,
        "mean": mean,
        "median": median,
        "std": std,
        "min": min_v,
        "max": max_v,
        "skew_ratio": skew_ratio,
        "cv": cv,
    }
