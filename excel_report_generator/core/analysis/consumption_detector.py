CONSUMPTION_KEYWORDS = [
    "sales", "revenue", "cost", "expense", "spend",
    "profit", "income", "amount", "price", "payment",
    "매출", "비용", "지출", "수익", "금액", "가격"
]
EXCLUDE_KEYWORDS = [
    "id", "idx", "index", "count", "qty", "quantity",
    "rate", "ratio", "percent", "pct",
    "score", "rank", "level",
    "flag", "is_", "has_"
]

def detect_consumption_columns(df: pd.DataFrame) -> list[str]:
    numeric_cols = df.select_dtypes(include="number").columns
    result = []

    for col in numeric_cols:
        col_lower = col.lower()

        # 1️⃣ 배제 키워드 먼저 컷
        if any(k in col_lower for k in EXCLUDE_KEYWORDS):
            continue

        # 2️⃣ 소비 키워드 매칭
        if any(k in col_lower for k in CONSUMPTION_KEYWORDS):
            result.append(col)
            continue

        # 3️⃣ 키워드 없을 때 값으로 판단 (fallback)
        series = df[col].dropna()
        if series.empty:
            continue

        # 음수 + 큰 절대값 → 비용/손익 가능성
        if series.min() < 0 and series.abs().mean() > 10:
            result.append(col)
            continue

        # 평균이 너무 작으면 비율/지표일 가능성
        if series.abs().mean() < 1:
            continue

        # 값 범위가 넓으면 소비 후보
        if series.max() - series.min() > series.mean() * 2:
            result.append(col)

    return result