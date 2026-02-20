import pandas as pd
from excel_report_generator.core.analysis.analysis_result import AnalysisResult

def analyze_dataframe(
    df: pd.DataFrame,
    correlation_threshold: float = 0.6,
) -> AnalysisResult:

    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    row_count = len(df)

    distributions = {}
    warnings = []
    # =========================
    # 분포 분석
    # =========================
    for col in numeric_cols:
        series = df[col].dropna()
        if len(series) < 2:
            warnings.append(f"{col} 컬럼은 데이터가 부족해 분석에서 제외되었습니다.")
            continue

        distributions[col] = {
            "count": len(series),
            "mean": float(series.mean()),
            "median": float(series.median()),
            "std": float(series.std()),
            "min": float(series.min()),
            "max": float(series.max()),
        }
    #경고
    if row_count < 5:
        warnings.append("표본 수가 적어 분석 결과의 신뢰도가 낮을 수 있습니다.")

    if len(numeric_cols) < 2:
        warnings.append("수치형 컬럼이 부족해 상관 분석이 제한적입니다.")

    # =========================
    # 상관 분석 파트
    # =========================
    if len(numeric_cols)>=2:
        correlations=df[numeric_cols].corr()
    else:
        correlations=pd.DataFrame()

    return AnalysisResult(
        enable_scatter=True,
        numeric_columns=numeric_cols,
        row_count=row_count,
        correlation_threshold=correlation_threshold,
        distributions=distributions,
        correlations=correlations,  # 🔑 절대 list 쓰지 말 것
        warnings=warnings,
    )

#그래프 레벨에 따른 차별화
def apply_graph_policy(analysis: AnalysisResult):
    if analysis.depth == "fast":
        analysis.enable_histogram = True
        analysis.enable_heatmap = False
        analysis.enable_scatter = False

    elif analysis.depth == "basic":
        analysis.enable_histogram = True
        analysis.enable_heatmap = True
        analysis.enable_scatter = False

    elif analysis.depth == "deep":
        analysis.enable_histogram = True
        analysis.enable_heatmap = True
        analysis.enable_scatter = True
