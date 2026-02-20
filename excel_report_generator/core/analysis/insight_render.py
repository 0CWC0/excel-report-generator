from excel_report_generator.core.analysis.analysis_result import AnalysisResult


def render_insights(
    analysis: AnalysisResult,
    depth: str = "basic",
) -> dict[str, list[str]]:
    insights: dict[str, list[str]] = {
        "summary": []
    }

    # =========================
    # 0️⃣ fast: 경고만
    # =========================
    if depth == "fast":
        for w in analysis.warnings:
            insights["summary"].append(w)
        return insights

    # =========================
    # 1️⃣ 공통: 경고
    # =========================
    for w in analysis.warnings:
        insights["summary"].append(w)

    # =========================
    # 2️⃣ 분포 요약 (depth별 문장 차이)
    # =========================
    for col, dist in analysis.distributions.items():
        mean = dist.get("mean")
        median = dist.get("median")

        if mean is None or median is None:
            continue

        if depth == "basic":
            insights["summary"].append(
                f"[{col}]는 평균 {mean:.2f}, 중앙값 {median:.2f}로 "
                f"전반적인 분포 수준을 확인할 수 있습니다."
            )

        elif depth == "deep":
            std = dist.get("std")
            min_val = dist.get("min")
            max_val = dist.get("max")

            insights["summary"].append(
                f"[{col}]는 평균 {mean:.2f}, 중앙값 {median:.2f}를 중심으로 "
                f"{min_val}~{max_val} 범위에 분포하며, "
                f"표준편차 {std:.2f}로 변동성이 관찰됩니다."
            )

            # 👉 deep 전용 해석 문장
            if abs(mean - median) / (abs(mean) + 1e-9) > 0.2:
                insights["summary"].append(
                    f"[{col}]는 평균과 중앙값 차이가 커 "
                    f"분포가 한쪽으로 치우쳤을 가능성이 있습니다."
                )

    # =========================
    # 3️⃣ 상관 인사이트 (depth가 보이게)
    # =========================
    if analysis.has_correlations():
        insights.setdefault("correlation", [])

        corr = analysis.correlations
        threshold = analysis.correlation_threshold

        for i, col_x in enumerate(corr.columns):
            for col_y in corr.columns[i + 1:]:
                val = corr.loc[col_x, col_y]

                if abs(val) < threshold:
                    continue

                direction = "양의" if val > 0 else "음의"
                strength = (
                    "강한" if abs(val) >= 0.8
                    else "뚜렷한" if abs(val) >= 0.6
                    else "약한"
                )

                # basic 문장
                insights["correlation"].append(
                    f"[{col_x}]와 [{col_y}]는 {strength} {direction} 상관관계를 보입니다 "
                    f"(상관계수 {val:.2f})."
                )

                # deep 전용 확장 해석
                if depth == "deep":
                    insights["correlation"].append(
                        f"이 관계는 특정 구간에서 더 두드러질 수 있으며, "
                        f"두 지표를 함께 해석하는 것이 의미 있을 수 있습니다."
                    )

                    if abs(val) >= 0.8:
                        insights["correlation"].append(
                            f"[{col_x}]–[{col_y}] 관계는 "
                            f"전체 데이터 구조를 이해하는 데 핵심 변수 쌍일 가능성이 있습니다."
                        )

    return insights
