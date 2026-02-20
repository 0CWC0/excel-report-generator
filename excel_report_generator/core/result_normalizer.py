import re

def infer_corr_severity(text: str) -> str:
    m = re.search(r"([01]\.\d+)", text)
    if not m:
        return "low"
    try:
        return "high" if float(m.group(1)) >= 0.9 else "low"
    except:
        return "low"


def normalize_result(result: dict) -> dict:
    if not isinstance(result, dict):
        return {}

    # ===== 파일명 =====
    result["file_name"] = (
        result.get("file_name")
        or result.get("input_file")
        or "unknown"
    )
    if not result.get("insights", {}).get("summary"):
        corrs = result.get("insights", {}).get("correlation", [])
        if corrs:
            result["insights"]["summary"] = [
                corrs[0] if isinstance(corrs[0], str) else corrs[0].get("text", "")
            ]

    # ===== 그래프 =====
    graphs = result.setdefault("graphs", {})
    files = graphs.get("files", [])

    summary = result.get("graph_summary", {})
    files += summary.get("histogram", [])
    files += summary.get("correlation_heatmap", [])
    files += summary.get("scatter", [])

    graphs["files"] = list(dict.fromkeys(
        f for f in files if isinstance(f, str)
    ))

    # ===== 인사이트 =====
    raw = result.get("insights", {})
    normalized = {}

    for key in ["summary", "correlation", "warning"]:
        items = []
        for item in raw.get(key, []):
            if isinstance(item, str):
                severity = (
                    infer_corr_severity(item)
                    if key == "correlation"
                    else ("high" if "강한" in item or "위험" in item else "low")
                )
                items.append({
                    "text": item,
                    "severity": severity,
                    "category": key,
                })
            elif isinstance(item, dict):
                items.append({
                    "text": item.get("text", ""),
                    "severity": item.get("severity", "low"),
                    "category": item.get("category", key),
                    "graph_title": item.get("graph_title"),
                })
        normalized[key] = items

    result["insights"] = normalized
    return result
