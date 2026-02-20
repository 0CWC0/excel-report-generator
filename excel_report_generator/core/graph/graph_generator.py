# graph/generate_graphs.py
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from typing import Literal
from matplotlib.ticker import FuncFormatter
from excel_report_generator.utils.logger import setup_logger
from excel_report_generator.core.graph.common_style import apply_common_style,clean_spines
from excel_report_generator.core.graph.plotters import plot_histogram,plot_scatter_pair
from excel_report_generator.core.heatmap.heatmap_bulider import build_correlation_heatmap
from excel_report_generator.core.analysis.analysis_result import AnalysisResult
from excel_report_generator.core.models.report_optitons import NumericGraphOptions,GraphStrategyOptions,LayoutOptions
from excel_report_generator.utils.file_utils import ensure_graph_dir
logger=setup_logger(__name__)

#축 공통 설정
def format_axis_value(value: float) -> str:
    abs_v = abs(value)

    if abs_v >= 1_000_000:
        return f"{value/1_000_000:.1f}M"
    if abs_v >= 1_000:
        return f"{value/1_000:.1f}k"
    return f"{value:.0f}"


def apply_yaxis_formatter():
    ax = plt.gca()
    ax.yaxis.set_major_formatter(
        FuncFormatter(lambda x, _: format_axis_value(x))
    )

#강조 포인트 확인용 함ㄴ
def find_highlight_point(series):
    """
    기본 전략: 마지막 값 강조
    나중에 max, min, spike로 교체 가능
    """
    if series.empty:
        return None

    return {
        "x_idx": series.index[-1],
        "y": series.iloc[-1],
        "label": f"{series.iloc[-1]:,.0f}"
    }



#선 그래프
def plot_line(
    x,
    y,
    path: str,
    title: str,
    xlabel: str = "",
    ylabel: str = "",
    highlight: dict | None = None,
):
    apply_common_style()
    from excel_report_generator.core.graph.common_style import COLOR_PALETTE

    fig, ax = plt.subplots(figsize=(10, 6), facecolor='#FAFAFA')

    ax.plot(x, y, linewidth=3.5, color=COLOR_PALETTE['primary'], marker='o', 
            markersize=6, markerfacecolor=COLOR_PALETTE['accent'], 
            markeredgecolor='white', markeredgewidth=1.5, zorder=3)
    ax.set_title(title, fontsize=16, fontweight='bold', pad=20, color=COLOR_PALETTE['dark'])
    ax.set_xlabel(xlabel, fontsize=13, fontweight='medium', color=COLOR_PALETTE['dark'])
    ax.set_ylabel(ylabel, fontsize=13, fontweight='medium', color=COLOR_PALETTE['dark'])
    ax.grid(axis="y", alpha=0.6, linestyle='--')
    ax.set_facecolor('#FFFFFF')

    apply_yaxis_formatter()

    if highlight:
        from excel_report_generator.core.graph.common_style import COLOR_PALETTE
        ax.scatter(
            highlight["x_idx"],
            highlight["y"],
            color=COLOR_PALETTE['accent'],
            s=200,
            zorder=5,
            edgecolors='white',
            linewidths=2,
        )
        ax.annotate(
            highlight["label"],
            (highlight["x_idx"], highlight["y"]),
            textcoords="offset points",
            xytext=(10, 10),
            fontsize=12,
            fontweight='bold',
            color=COLOR_PALETTE['dark'],
            bbox=dict(boxstyle='round,pad=0.5', facecolor='white', alpha=0.8, edgecolor=COLOR_PALETTE['accent'], linewidth=2)
        )

    fig.tight_layout(pad=1.5)  # 여백 추가
    fig.savefig(path, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')
    plt.close(fig)

#막대 그래프
def plot_bar(
    values,
    path: str,
    title: str,
    xlabel: str = "",
    ylabel: str = "",
    top_n: int = 7,
):
    apply_common_style()

    # 정렬 & 컷
    data = (
        values.sort_values(ascending=False)
        .head(top_n)
    )

    apply_common_style()
    from excel_report_generator.core.graph.common_style import COLOR_PALETTE, get_gradient_colors
    
    fig, ax = plt.subplots(figsize=(10, 6), facecolor='#FAFAFA')
    
    # 그라데이션 색상 적용
    gradient_colors = get_gradient_colors(len(data))
    bars = ax.bar(
        data.index,
        data.values,
        color=gradient_colors,
        edgecolor='white',
        linewidth=1.5,
        alpha=0.9
    )

    ax.set_title(title, fontsize=16, fontweight='bold', pad=20, color=COLOR_PALETTE['dark'])
    ax.set_xlabel(xlabel, fontsize=13, fontweight='medium', color=COLOR_PALETTE['dark'])
    ax.set_ylabel(ylabel, fontsize=13, fontweight='medium', color=COLOR_PALETTE['dark'])
    ax.grid(axis="y", alpha=0.6, linestyle='--')
    ax.set_facecolor('#FFFFFF')
    clean_spines(ax)

    # 값 표시 (개선된 스타일)
    for bar in bars:
        h = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            h,
            f"{h:,.0f}",
            ha="center",
            va="bottom",
            fontsize=11,
            fontweight='bold',
            color=COLOR_PALETTE['dark']
        )

    plt.tight_layout()
    plt.savefig(path, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')
    plt.close()

def sort_insights_for_report(insights: list[dict]) -> list[dict]:
    correlation = []
    distribution = []

    for ins in insights:
        if ins.get("type") == "correlation":
            correlation.append(ins)
        else:
            distribution.append(ins)

    # 🔑 히트맵 id 기준 정렬
    correlation.sort(key=lambda x: x.get("id", 0))

    return correlation + distribution

import os

def generate_graphs(
    df,
    analysis: AnalysisResult,
    file_name: str,
    out_dir: str,
    *,
    mode: Literal["on", "none"],
    analysis_depth: Literal["fast", "basic", "deep"],
    numeric_options: NumericGraphOptions,
    strategy_options: GraphStrategyOptions,
    layout_options: LayoutOptions,
) -> dict:
    """
    분석 depth 기준 그래프 생성기

    depth 정책:
    - fast  : 그래프 생성 안 함
    - basic : 히스토그램(상위 3), 히트맵
    - deep  : 히스토그램(전체), 히트맵, scatter
    """

    base_name = os.path.splitext(file_name)[0]

    # 항상 동일한 구조 반환
    result = {
        "output_dir": out_dir,
        "files": [],
        "success": False,
    }

    # -------------------------
    # Early exit
    # -------------------------
    if mode == "none" or analysis_depth == "fast":
        return result

    numeric_cols = analysis.numeric_columns
    if not numeric_cols:
        return result

    os.makedirs(out_dir, exist_ok=True)

    graph_files: list[str] = []

    hist_dir = ensure_graph_dir(out_dir, "histogram")
    heatmap_dir = ensure_graph_dir(out_dir, "heatmap")
    scatter_dir = ensure_graph_dir(out_dir, "scatter")

    # =========================================================
    # 1️⃣ Histogram
    # =========================================================
    if analysis.enable_histogram:

        hist_cols = numeric_cols

        # basic: 표준편차 상위 3개만
        if analysis_depth == "basic":
            scored = []
            for col in numeric_cols:
                dist = analysis.distributions.get(col)
                std = dist.get("std") if isinstance(dist, dict) else None
                if std is not None:
                    scored.append((col, std))

            scored.sort(key=lambda x: x[1], reverse=True)
            hist_cols = [col for col, _ in scored[:3]]

        for col in hist_cols:
            dist = analysis.distributions.get(col)
            count = dist.get("count") if isinstance(dist, dict) else None
            if not count or count < 2:
                continue

            path = os.path.join(hist_dir, f"{base_name}_{col}_hist.png")

            try:
                plot_histogram(
                    data=df,
                    column=col,
                    save_path=path,
                    numeric_options=numeric_options,
                    layout_options=layout_options,
                )
                graph_files.append(path)
            except Exception as e:
                logger.warning(f"histogram skipped ({col}): {e}")

    # =========================================================
    # 2️⃣ Correlation Heatmap
    # =========================================================
    if (
        analysis.enable_heatmap
        and analysis.has_correlations()
        and len(numeric_cols) >= 2
    ):
        try:
            heatmap_path = os.path.join(
                heatmap_dir,
                f"{base_name}_correlation_heatmap.png",
            )

            success = build_correlation_heatmap(
                corr=analysis.correlations,
                out_path=heatmap_path,
                threshold=analysis.correlation_threshold,
                layout_options=layout_options,
            )

            if success:
                graph_files.append(heatmap_path)

        except Exception as e:
            logger.warning(f"heatmap skipped: {e}")

    # =========================================================
    # 3️⃣ Scatter plots (deep only)
    # =========================================================
    if (
        analysis_depth == "deep"
        and analysis.enable_scatter
        and analysis.has_correlations()
    ):
        corr_df = analysis.correlations
        threshold = analysis.correlation_threshold

        for i, col_x in enumerate(corr_df.columns):
            for col_y in corr_df.columns[i + 1 :]:
                corr_val = corr_df.loc[col_x, col_y]
                if abs(corr_val) < threshold:
                    continue

                path = os.path.join(
                    scatter_dir,
                    f"{base_name}_{col_x}_vs_{col_y}_scatter.png",
                )

                try:
                    plot_scatter_pair(
                        data=df,
                        x=col_x,
                        y=col_y,
                        corr_value=corr_val,
                        save_path=path,
                        layout_options=layout_options,
                    )
                    graph_files.append(path)
                except Exception as e:
                    logger.warning(
                        f"scatter skipped ({col_x}, {col_y}): {e}"
                    )

    # =========================================================
    # Result
    # =========================================================
    result["files"] = graph_files
    result["success"] = bool(graph_files)

    return result


