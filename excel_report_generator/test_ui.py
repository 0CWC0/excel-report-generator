import tkinter as tk
from AnalysisWindow import AnalysisWindow

# 최소 mock result
mock_result = {
    "file_name": "test.xlsx",
    "graphs": {
        "files": [
            "sample_graph.png"
        ]
    },
    "insights": {
        "summary": [
            {
                "text": "매출이 전년 대비 15% 증가하였다",
                "graph_title": "분포 히스토그램"
            }
        ],
        "correlation": [
            {
                "text": "변수 A와 B 간 상관계수가 0.82로 매우 높게 나타났다",
                "graph_title": "상관 히트맵"
            }
        ]
    }
}

root = tk.Tk()
root.withdraw()  # 메인 창 숨김
AnalysisWindow(root, mock_result)
root.mainloop()
