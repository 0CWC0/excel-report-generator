import numpy as np
import matplotlib
matplotlib.use("Agg")  # GUI 백엔드 사용 방지 (macOS Tk 충돌 예방)
import matplotlib.pyplot as plt
import seaborn as sns
from excel_report_generator.core.graph.common_style import apply_common_style
from excel_report_generator.core.models.report_optitons import LayoutOptions
def build_correlation_heatmap(
    *,
    corr,
    out_path: str,
    threshold: float,
    layout_options: LayoutOptions,
) -> bool:
    apply_common_style()
    if corr is None or corr.empty:
        return False

    # =========================================================
    # threshold 마스킹
    # =========================================================
    mask = np.abs(corr) < threshold

    # =========================================================
    # Figure
    # =========================================================
    fig, ax = plt.subplots(
        figsize=layout_options.figsize,
        dpi=layout_options.dpi,
    )

    # =========================================================
    # Heatmap (개선된 스타일)
    # =========================================================
    from excel_report_generator.core.graph.common_style import COLOR_PALETTE
    
    # 더 세련된 색상 맵 사용
    sns.heatmap(
        corr,
        mask=mask,
        cmap="RdYlBu_r",  # 더 세련된 색상
        vmin=-1,
        vmax=1,
        annot=True,
        fmt=".2f",
        square=True,
        linewidths=1.5,  # 더 두꺼운 선
        linecolor='white',
        cbar_kws={"shrink": 0.8, "label": "상관계수"},
        ax=ax,
        annot_kws={"size": 10, "weight": "bold", "color": "white"},
    )

    ax.set_title(
        f"상관관계 히트맵 (|r| ≥ {threshold})",
        fontsize=16,
        fontweight='bold',
        pad=20,
        color=COLOR_PALETTE['dark']
    )
    
    ax.set_facecolor('#FAFAFA')
    plt.setp(ax.get_xticklabels(), rotation=45, ha='right', fontsize=11)
    plt.setp(ax.get_yticklabels(), fontsize=11)

    plt.tight_layout(pad=1.5)
    plt.savefig(out_path, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')
    plt.close(fig)

    return True
