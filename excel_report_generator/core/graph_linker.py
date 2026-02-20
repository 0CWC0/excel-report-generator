def auto_link_insights(insights: dict, graphs: list[dict]):
    """
    insights: normalize된 insights
    graphs: [{"title", "type", ...}]
    """

    def pick_graph(gtype: str):
        for g in graphs:
            if g.get("type") == gtype:
                return g
        return None

    for items in insights.values():
        for ins in items:
            if ins.get("graph_title"):
                continue

            text = ins.get("text", "")
            text_l = text.lower()

            if "상관" in text or "correlation" in text_l:
                g = pick_graph("heatmap")
            elif any(k in text for k in ["분포", "이상", "급증", "급감"]):
                g = pick_graph("histogram")
            else:
                g = None

            if not g:
                g = pick_graph("heatmap") or pick_graph("histogram")

            if g:
                ins["graph_title"] = g["title"]
