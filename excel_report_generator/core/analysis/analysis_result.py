# analysis/analysis_result.py
import pandas as pd
from dataclasses import dataclass, field
from typing import Dict, Any, List

@dataclass
class AnalysisResult:
    numeric_columns: List[str]
    row_count: int
    correlation_threshold: float

    depth: str = "basic"

    enable_histogram: bool = True
    enable_heatmap: bool = False
    enable_scatter: bool = False

    distributions: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    correlations: pd.DataFrame = field(default_factory=pd.DataFrame)
    warnings: List[str] = field(default_factory=list)

    def has_correlations(self) -> bool:
        return not self.correlations.empty

