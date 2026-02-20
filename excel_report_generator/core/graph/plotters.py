from excel_report_generator.core.models.report_optitons import (
    NumericGraphOptions,
    LayoutOptions,
)
from excel_report_generator.core.graph.common_style import apply_common_style

def _detect_outliers_iqr(series, k: float):
    q1 = series.quantile(0.25)
    q3 = series.quantile(0.75)
    iqr = q3 - q1

    if iqr == 0:
        return series.iloc[0:0], None, None

    lower = q1 - k * iqr
    upper = q3 + k * iqr

    mask = (series < lower) | (series > upper)
    return series[mask], lower, upper

def plot_histogram(
    *,
    data,
    column: str,
    save_path: str,
    numeric_options: NumericGraphOptions,
    layout_options: LayoutOptions,
):
    import matplotlib.pyplot as plt
    import numpy as np

    apply_common_style()

    # =========================================================
    # 데이터 준비
    # =========================================================
    original_series = data[column].dropna()
    if original_series.empty:
        return

    series = original_series.copy()

    # =========================================================
    # 이상치 계산 (단 1회, 원본 기준)
    # =========================================================
    outliers = None
    lower = upper = None

    if numeric_options.show_outliers and numeric_options.outlier_method == "iqr":
        try:
            outliers, lower, upper = _detect_outliers_iqr(
                original_series,
                numeric_options.outlier_threshold,
            )

            if numeric_options.clip_outliers and lower is not None:
                series = series.clip(lower, upper)

        except Exception:
            outliers = None

    # =========================================================
    # Figure / Axes
    # =========================================================
    fig, ax = plt.subplots(
        figsize=layout_options.figsize,
        dpi=layout_options.dpi,
    )

    # =========================================================
    # Histogram (그라데이션 스타일)
    # =========================================================
    from excel_report_generator.core.graph.common_style import COLOR_PALETTE, get_gradient_colors
    
    n_bins = min(50, len(series) // 5) if len(series) > 20 else "auto"
    counts, bins, patches = ax.hist(
        series,
        bins=n_bins,
        alpha=0.85,
        edgecolor="white",
        linewidth=1.2,
        color=COLOR_PALETTE['primary'],
    )
    
    # 그라데이션 효과 적용
    if len(patches) > 1:
        gradient_colors = get_gradient_colors(len(patches))
        for patch, color in zip(patches, gradient_colors):
            patch.set_facecolor(color)
            patch.set_edgecolor('white')
            patch.set_linewidth(1.2)

    # =========================================================
    # 중심 경향
    # =========================================================
    if numeric_options.show_mean:
        mean_val = series.mean()
        ax.axvline(
            mean_val,
            color=COLOR_PALETTE['accent'],
            linestyle='--',
            linewidth=2.5,
            alpha=0.9,
            label=f"평균: {mean_val:,.2f}",
            zorder=4,
        )

        if numeric_options.annotate_values:
            ax.annotate(
                numeric_options.annotation_format.format(
                    name="mean",
                    value=mean_val,
                ),
                xy=(mean_val, ax.get_ylim()[1]),
                xytext=(5, -15),
                textcoords="offset points",
                rotation=90,
                va="top",
            )

    if numeric_options.show_median:
        median_val = series.median()
        ax.axvline(
            median_val,
            color=COLOR_PALETTE['secondary'],
            linestyle='-.',
            linewidth=2.5,
            alpha=0.9,
            label=f"중앙값: {median_val:,.2f}",
            zorder=4,
        )

    # =========================================================
    # 극값
    # =========================================================
    if numeric_options.show_min:
        ax.axvline(series.min(), color="gray", linestyle="--", alpha=0.6, label="Min")

    if numeric_options.show_max:
        ax.axvline(series.max(), color="gray", linestyle="--", alpha=0.6, label="Max")

    # =========================================================
    # 분위수
    # =========================================================
    for q in numeric_options.show_quantiles:
        try:
            q_val = series.quantile(q)
            ax.axvline(
                q_val,
                color="purple",
                linestyle="--",
                alpha=0.6,
                label=f"Q{int(q * 100)}",
            )
        except Exception:
            continue

    # =========================================================
    # KDE (선택)
    # =========================================================
    if numeric_options.show_kde:
        try:
            from scipy.stats import gaussian_kde

            kde = gaussian_kde(series)
            x = np.linspace(series.min(), series.max(), 200)
            ax2 = ax.twinx()
            ax2.plot(x, kde(x), color="green", alpha=0.5)
            ax2.set_ylabel("Density")
            ax2.set_yticks([])
        except Exception:
            pass

    # =========================================================
    # 이상치 시각화 (원본 기준)
    # =========================================================
    if (
        numeric_options.highlight_outliers
        and outliers is not None
        and not outliers.empty
    ):
        y = [ax.get_ylim()[1] * 0.02] * len(outliers)
        ax.scatter(
            outliers,
            y,
            color=numeric_options.highlight_color,
            s=30,
            alpha=0.8,
            label="Outliers",
            zorder=5,
        )

    # =========================================================
    # 마무리 (개선된 스타일)
    # =========================================================
    from excel_report_generator.core.graph.common_style import COLOR_PALETTE
    
    # 통계 정보 추가
    mean_val = series.mean()
    median_val = series.median()
    std_val = series.std()
    
    # 제목에 통계 정보 포함
    title_text = f"{column}\n평균: {mean_val:,.2f} | 중앙값: {median_val:,.2f} | 표준편차: {std_val:,.2f}"
    ax.set_title(title_text, fontsize=15, fontweight='bold', pad=20, color=COLOR_PALETTE['dark'])
    ax.set_xlabel(column, fontsize=13, fontweight='medium', color=COLOR_PALETTE['dark'])
    ax.set_ylabel("빈도", fontsize=13, fontweight='medium', color=COLOR_PALETTE['dark'])
    
    # 배경색 약간 추가
    ax.set_facecolor('#FAFAFA')

    if numeric_options.show_legend:
        handles, labels = ax.get_legend_handles_labels()
        by_label = dict(zip(labels, handles))
        ax.legend(by_label.values(), by_label.keys())

    plt.tight_layout(pad=1.5)
    plt.savefig(save_path, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')
    plt.close(fig)

def plot_scatter_pair(
    *,
    data,
    x: str,
    y: str,
    corr_value: float,
    save_path: str,
    layout_options: LayoutOptions,
):
    import numpy as np
    apply_common_style()
    fig, ax = plt.subplots(
        figsize=layout_options.figsize,
        dpi=layout_options.dpi,
    )

    from excel_report_generator.core.graph.common_style import COLOR_PALETTE
    
    # 산점도에 그라데이션 효과 적용
    scatter = ax.scatter(
        data[x],
        data[y],
        alpha=0.7,
        s=80,  # 더 큰 점
        c=COLOR_PALETTE['primary'],
        edgecolors='white',
        linewidths=1.5,
        zorder=3,
    )

    # 회귀선 (개선된 스타일)
    try:
        try:
            coeffs = np.polyfit(data[x], data[y], 1)
            m, b = coeffs[:2]
        except Exception:
            m = b = None
        if m is not None and b is not None:
            xs = np.array(ax.get_xlim())
            ax.plot(xs, m * xs + b, linestyle="--", linewidth=2.5, 
                   color=COLOR_PALETTE['accent'], alpha=0.8, label='회귀선', zorder=2)
    except Exception:
        pass

    # 상관계수에 따른 색상 선택
    abs_corr = abs(corr_value)
    if abs_corr > 0.7:
        corr_color = COLOR_PALETTE['accent']
    elif abs_corr > 0.4:
        corr_color = COLOR_PALETTE['warning']
    else:
        corr_color = COLOR_PALETTE['info']
    
    ax.set_xlabel(x, fontsize=13, fontweight='medium', color=COLOR_PALETTE['dark'])
    ax.set_ylabel(y, fontsize=13, fontweight='medium', color=COLOR_PALETTE['dark'])
    ax.set_title(
        f"{x} vs {y}\n상관계수: {corr_value:.3f}",
        fontsize=15,
        fontweight='bold',
        pad=20,
        color=COLOR_PALETTE['dark']
    )
    
    # 배경색
    ax.set_facecolor('#FAFAFA')
    
    # 상관계수 텍스트 박스 추가
    textstr = f'r = {corr_value:.3f}'
    props = dict(boxstyle='round,pad=0.8', facecolor=corr_color, alpha=0.3, edgecolor=corr_color, linewidth=2)
    ax.text(0.05, 0.95, textstr, transform=ax.transAxes, fontsize=12,
            verticalalignment='top', bbox=props, fontweight='bold', color=COLOR_PALETTE['dark'])
    
    # 범례 추가 (회귀선이 있는 경우)
    if m is not None and b is not None:
        ax.legend(loc='upper right', framealpha=0.9)

    plt.tight_layout(pad=1.5)
    plt.savefig(save_path, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')
    plt.close(fig)

