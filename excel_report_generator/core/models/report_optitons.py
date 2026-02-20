# excel_report_generator/config/report_options.py

from dataclasses import dataclass, field
from typing import Optional, Literal
import os

from excel_report_generator.config.settings import REPORT_DIR, GRAPH_DIR

@dataclass(slots=True)
class AnalysisOptions:
    depth: Literal["fast", "basic", "deep"] = "basic"

    enable_correlation: bool = True
    enable_scatter: bool = True
    columns: list[str] | None = None

    def normalize(self):
        if self.columns:
            self.columns = [c.strip() for c in self.columns if c.strip()]
            if not self.columns:
                self.columns = None

@dataclass(slots=True)
class InsightOptions:
    enabled: bool = True
    language: Literal["en", "ko"] = "ko"
    detail_level: Literal["short", "medium"] = "medium"

@dataclass(slots=True)
class NumericGraphOptions:
    # 중심 경향
    show_mean: bool = True
    show_median: bool = True

    # 극값
    show_min: bool = True
    show_max: bool = True

    # 분위수
    show_quantiles: list[float] = field(default_factory=lambda: [0.25, 0.75])

    # 분포
    show_kde: bool = True

    # 이상치
    show_outliers: bool = True
    outlier_method: Literal["iqr", "zscore"] = "iqr"
    outlier_threshold: float = 1.5
    highlight_outliers: bool = True
    clip_outliers: bool = False

    # 가독성
    annotate_values: bool = True
    annotation_format: str = "{name}={value:.2f}"
    show_legend: bool = True

    # 스타일
    highlight_color: str = "red"
    line_style: str = "--"
    line_alpha: float = 0.7
    line_width: float = 1.2

@dataclass(slots=True)
class GraphStrategyOptions:
    show_baseline: bool = True
    show_extremes: bool = True
    show_trend: bool = False
    show_volatility: bool = False

    baseline_method: Literal["mean", "median"] = "mean"
    extremes_mode: Literal["minmax", "top_n"] = "minmax"
    trend_method: Literal["rolling", "regression"] = "rolling"
    volatility_window: int = 5

@dataclass(slots=True)
class LayoutOptions:
    figsize: tuple[int, int] = (10, 6)
    dpi: int = 100
    theme: str = "default"

@dataclass(slots=True)
class GraphRenderOptions:
    mode: Literal["on", "none"] = "on"
    include_chart: bool = True

    numeric: NumericGraphOptions = field(default_factory=NumericGraphOptions)
    strategy: GraphStrategyOptions = field(default_factory=GraphStrategyOptions)
    layout: LayoutOptions = field(default_factory=LayoutOptions)

    def normalize(self):
        if not self.include_chart:
            self.mode = "none"

        if self.mode not in ("on", "none"):
            raise ValueError(f"Invalid graph mode: {self.mode}")

@dataclass(slots=True)
class ReportOptions:
    input_file: Optional[str] = None

    open_target: Literal["summary", "all", "none"] = "summary"

    analysis: AnalysisOptions = field(default_factory=AnalysisOptions)
    graph: GraphRenderOptions = field(default_factory=GraphRenderOptions)
    insight: InsightOptions = field(default_factory=InsightOptions)

    output_dir: Optional[str] = None

    # 파생 필드
    report_dir: str = field(init=False)
    graph_dir: str = field(init=False)

    def __post_init__(self):
        self.analysis.normalize()
        self.graph.normalize()

        self.report_dir = self.output_dir or REPORT_DIR
        self.graph_dir = GRAPH_DIR

    def with_file(self, file_name: str):
        self.input_file = os.path.basename(file_name)
        return self
