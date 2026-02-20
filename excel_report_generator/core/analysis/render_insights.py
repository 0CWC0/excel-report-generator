# insight/render_distribution_insight.py
from typing import Dict, List

#수치 판별 함수
def judge_distribution(dist: dict) -> dict:
    mean = dist["mean"]
    std = dist["std"]
    min_v = dist["min"]
    max_v = dist["max"]

    spread = std / (mean + 1e-9)

    return {
        "spread_level": (
            "낮음" if spread < 0.3 else
            "보통" if spread < 0.6 else
            "큼"
        ),
        "range_ratio": (max_v - min_v) / (abs(mean) + 1e-9),
    }

def render_correlation_insights(
    correlations: List[Dict[str, float]],
) ->dict[str, list[str]]:
    insights: dict[str, list[str]]  = {
        "summary":[]
    }

    if not correlations:
        return insights

    insights["summary"].append("📊 상관관계 분석 결과 요약입니다.")

    for item in correlations:
        x = item["x"]
        y = item["y"]
        corr = item["corr"]
        abs_corr = abs(corr)

        direction = "양의" if corr > 0 else "음의"

        if abs_corr >= 0.8:
            strength = "매우 강한"
        elif abs_corr >= 0.6:
            strength = "뚜렷한"
        else:
            strength = "의미 있는"

        insights["summary"].append(
            f"- {x}와 {y} 사이에는 {strength} {direction} 상관관계가 관찰됩니다."
        )

    insights["summary"].append(
        "이 관계들은 히트맵에서 강조되어 표시된 항목들로, "
        "지표 간 동반 변화 가능성을 시사합니다."
    )

    return insights

def render_distribution_insight(
    col: str,
    dist: dict,
) -> str:
    judge = judge_distribution(dist)

    base = (
        f"`{col}` 컬럼은 평균 {dist['mean']:.2f}를 중심으로 "
        f"값이 분포되어 있습니다."
    )

    if judge["spread_level"] == "낮음":
        spread_text = "전반적으로 값의 변동이 크지 않아 비교적 안정적인 분포를 보입니다."
    elif judge["spread_level"] == "보통":
        spread_text = "값의 변동 폭이 적당해 일반적인 분포 특성을 가집니다."
    else:
        spread_text = "값의 변동 폭이 커 데이터 간 차이가 뚜렷하게 나타납니다."

    return f"{base} {spread_text}"

