def summarize_graph_results(graph_files: list[str]) -> dict:
    summary = {
        "histogram": [],
        "correlation_heatmap": [],
        "scatter": [],
    }

    for path in graph_files:
        name = path.lower()

        if "_hist" in name:
            summary["histogram"].append(path)
        elif "correlation_heatmap" in name:
            summary["correlation_heatmap"].append(path)
        elif "_vs_" in name and "scatter" in name:
            summary["scatter"].append(path)

    return summary


def render_graph_summary_text(summary: dict) -> list[tuple[str, list[str]]]:
    """
    return: [(insight_line, [graph_paths])]
    """
    results = []

    if summary["histogram"]:
        results.append((
            f"수치 분포 히스토그램 {len(summary['histogram'])}개가 생성되었습니다.",
            summary["histogram"]
        ))

    if summary["correlation_heatmap"]:
        results.append((
            "변수 간 상관관계를 보여주는 히트맵이 생성되었습니다.",
            summary["correlation_heatmap"]
        ))

    if summary["scatter"]:
        results.append((
            f"강한 상관관계를 가진 변수 쌍 {len(summary['scatter'])}개에 대해 산점도가 생성되었습니다.",
            summary["scatter"]
        ))

    if not results:
        results.append(("생성된 그래프가 없습니다.", []))

    return results

