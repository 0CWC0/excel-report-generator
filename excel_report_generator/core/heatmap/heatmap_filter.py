def filter_correlations(
    corr_df,
    threshold: float,
):
    # 절댓값 기준 필터
    filtered = corr_df.where(
        abs(corr_df) >= threshold
    )

    # 자기 자신과의 상관 제거
    for col in filtered.columns:
        filtered.loc[col, col] = None

    return filtered

import numpy as np

def upper_triangle_only(df):
    mask = np.tril(np.ones(df.shape)).astype(bool)
    return df.mask(mask)

def select_top_correlated_columns(
    corr_df,
    top_n: int = 10,
):
    scores = (
        corr_df.abs()
        .sum()
        .sort_values(ascending=False)
    )
    selected = scores.head(top_n).index
    return corr_df.loc[selected, selected]
