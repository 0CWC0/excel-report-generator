import tkinter as tk
import os
import re
import random
import sys
import subprocess
from tkinter import ttk
from excel_report_generator.core.result_normalizer import normalize_result
from excel_report_generator.core.graph_linker import auto_link_insights
from excel_report_generator.utils.file_utils import resource_path
from PIL import Image, ImageTk
from tkinter import messagebox
from tkinter import filedialog
from openpyxl import Workbook

INSIGHT_STYLE = {
    "high": {
        "icon": "🔥",
        "fg": "#d93025",
        "bg": "#fdecea",   # 연한 빨강 배경
    },
    "medium": {
        "icon": "⚠️",
        "fg": None,
        "bg": None,
    },
    "low": {
        "icon": "•",
        "fg": None,
        "bg": None,
    },
}
IMPORTANT_KEYWORDS = {
    "high": ["이상", "급증", "급감", "강한", "뚜렷", "유의미", "위험"],
    "medium": ["상관", "증가", "감소", "변화"],
}
SECTION_LABEL = {
    "summary": "요약",
    "correlation": "상관관계 분석",
    "warning": "주의할 점",
}
REPORT_SENTENCE_SHORT = [
    "본 데이터 분석 결과, {text}",
    "분석 결과에 따르면, {text}",
    "{text}",
]
REPORT_SENTENCE_LONG = [
    "본 데이터 분석 결과, {text} 이는 전반적인 데이터 특성을 보여준다.",
    "분석 결과에 따르면, {text} 해당 결과는 유의미한 경향을 시사한다.",
    "{text} 이러한 결과는 데이터 해석에 중요한 의미를 가진다.",
]
NUMBER_PATTERN = re.compile(r"\d+(?:\.\d+)?%?")
from pathlib import Path

APP_DIR = Path.home() / "Library/Application Support/ExcelReportGenerator"
APP_DIR.mkdir(parents=True, exist_ok=True)

class AnalysisWindow(tk.Toplevel):
    def __init__(self, parent, result: dict):
        super().__init__(parent)
        self.title("분석 결과")
        self.configure(bg="red")
        self.result = normalize_result(result)

        # __init__에서는 생성만
        self.summary_frame = tk.Frame(self,bg="#f5f7fa")
        self.summary_text = tk.Label(
            self.summary_frame,
            text="",
            bg="#f5f7fa",
            font=("Apple SD Gothic Neo", 11),
            anchor="w",
            justify="left"
        )

        self.summary_number = tk.Label(
            self.summary_frame,
            text="",
            bg="#f5f7fa",
            fg="#d93025",
            font=("Apple SD Gothic Neo", 11, "bold"),
            anchor="w"
        )

        self.summary_frame.bind("<Button-1>", self._on_summary_clicked)
        self.summary_text.bind("<Button-1>", self._on_summary_clicked)
        self.summary_number.bind("<Button-1>", self._on_summary_clicked)

        self.summary_frame.bind("<Enter>", lambda e: self.summary_frame.config(cursor="hand2"))
        self.summary_frame.bind("<Leave>", lambda e: self.summary_frame.config(cursor=""))

        # ===== 상태 =====
        self.graph_index = {}
        self.graph_node_map = {}
        self._graph_photo = None
        self.active_insight_tag = None
        self.active_insight = None

        # ===== UI =====
        self._build_ui()
        self._load_result(self.result)

        self.geometry("1000x720")
        self.update_idletasks()
        self.after(0, lambda: self.minsize(1000, 720))

        #report 용
        self.report_candidates = []
        self.selected_report_index = 0

    def _build_report_sentence(self, insight):
        text = insight.get("text", "").strip()
        length = len(text)

        if length < 40:
            pattern = random.choice(REPORT_SENTENCE_SHORT)
            return pattern.format(text=text)

        pattern = random.choice(REPORT_SENTENCE_LONG)
        return pattern.format(text=text)

    def _flash_summary(self):
        self.summary_frame.config(bg="#e8f0fe")
        self.after(180, lambda: self.summary_frame.config(bg="#f5f7fa"))

    def _on_summary_clicked(self, event=None):
        self._flash_summary()
        summaries = self.result.get("insights", {}).get("summary", [])
        if not summaries:
            return

        primary = summaries[0]

        # 보고서 문장 업데이트
        self._update_report_sentence(primary)

        # 연결된 그래프 포커스 + 강조
        self._focus_related_graph(primary)

    def _update_summary(self):
        summaries = self.result["insights"].get("summary", [])
        if not summaries:
            self.summary_text.config(text="📌 주요 변화가 발견되지 않았습니다.")
            self.summary_number.config(text="")
            return

        text = summaries[0].get("text", "")

        # 숫자 분리
        m = re.search(r"\d+(\.\d+)?%?", text)
        if m:
            before = text[:m.start()]
            number = m.group()
            after = text[m.end():]

            self.summary_text.config(text=f"📌 {before}{after}")
            self.summary_number.config(text=number)
        else:
            self.summary_text.config(text=f"📌 {text}")
            self.summary_number.config(text="")

    # ================= UI =================
    def _build_ui(self):
        self.paned = ttk.PanedWindow(self, orient="vertical")
        self.paned.pack(fill="both", expand=True)

        style = ttk.Style(self)
        style.theme_use("default")

        style.map(
            "Treeview",
            background=[("selected", "#e8f0fe")],
            foreground=[("selected", "#1a73e8")]
        )

        style.configure(
            "Treeview",
            rowheight=26,
            font=("Apple SD Gothic Neo", 10)
        )

        graph_frame = ttk.Frame(self.paned, height=400)
        insight_frame = ttk.Frame(self.paned, height=300)

        graph_frame.pack_propagate(False)
        insight_frame.pack_propagate(False)

        self.paned.add(graph_frame, weight=4)
        self.paned.add(insight_frame, weight=1)

        self._build_graph_area(graph_frame)
        self._build_insight_area(insight_frame)

    def _build_graph_area(self, parent):
        # 요약 바 (graph_frame 소속)
        self.summary_frame.pack(in_=parent, fill="x", padx=8, pady=6)
        self.summary_text.pack(side="left")
        self.summary_number.pack(side="left")

        # 본문 영역
        body = ttk.Frame(parent)
        body.pack(fill="both", expand=True)

        # 좌: 트리
        self.graph_tree = ttk.Treeview(body, show="tree")
        self.graph_tree.pack(side="left", fill="y", padx=(8, 4))
        self.graph_tree.bind("<<TreeviewSelect>>", self._on_graph_selected)

        # 우: 미리보기 (※ body 안에!)
        self.preview_frame = tk.Frame(body, bg="#ffffff")
        self.preview_frame.pack(side="left", fill="both", expand=True, padx=(4, 8))

        self.preview_label = tk.Label(self.preview_frame, bg="#ffffff")
        self.preview_label.pack(pady=8)

        self.info_label = tk.Label(
            self.preview_frame,
            text="그래프를 선택하세요",
            justify="left",
            bg="#ffffff",
            fg="#333",
            font=("Apple SD Gothic Neo", 10)
        )
        self.info_label.pack(anchor="w", padx=12, pady=6)

    def _build_insight_area(self, parent):
        # 필터 버튼
        filter_btns = ttk.Frame(parent)
        filter_btns.pack(fill="x", padx=8, pady=4)

        ttk.Button(filter_btns, text="전체",
                   command=lambda: self._render_insights()).pack(side="left", padx=2)
        ttk.Button(filter_btns, text="요약",
                   command=lambda: self._render_insights("summary")).pack(side="left", padx=2)
        ttk.Button(filter_btns, text="상관관계",
                   command=lambda: self._render_insights("correlation")).pack(side="left", padx=2)

        # 보고서 문장
        self.report_text = tk.Text(
            parent,
            height=4,
            state="disabled",
            bg="#fafafa",
            font=("Apple SD Gothic Neo", 11)
        )
        self.report_text.tag_config(
            "number",
            foreground="#d93025",
            font=("Apple SD Gothic Neo", 11, "bold")
        )
        self.report_text.pack(fill="x", padx=8, pady=6)
        # 하단 버튼 영역
        bottom = ttk.Frame(parent)
        bottom.pack(fill="x", padx=8, pady=6)

        self.copy_button = ttk.Button(
            bottom,
            text="📋 문장 복사",
            command=self._copy_report_text
        )
        self.copy_button.pack(side="left")

        # 버튼 안뜨는거 해결해보기
        ttk.Button(bottom, text="📄 PDF 저장",
                   command=self._export_pdf).pack(side="right", padx=2)
        ttk.Button(bottom, text="📊 Excel 저장",
                   command=self._export_excel).pack(side="right", padx=2)

        # 인사이트 본문
        body = ttk.Frame(parent)
        body.pack(fill="both", expand=True)

        self.insight_box = tk.Text(
            body,
            wrap="word",
            state="disabled",
            font=("Apple SD Gothic Neo", 11)
        )
        self.insight_box.tag_config("active_insight", background="#e8f0fe")
        self.insight_box.tag_config("num", foreground="#d93025",
                                    font=("Apple SD Gothic Neo", 11, "bold"))
        self.insight_box.pack(side="left", fill="both", expand=True)

        scroll = ttk.Scrollbar(body, command=self.insight_box.yview)
        scroll.pack(side="right", fill="y")
        self.insight_box.config(yscrollcommand=scroll.set)


    # ================= Load =================
    def _load_result(self, result):
        self._build_graph_index(result)
        auto_link_insights(result["insights"], sum(self.graph_index.values(), []))
        self._populate_graph_tree()
        self._render_insights()
        self._auto_select_first_graph()
        self._update_summary()

    # ================= Graph =================
    def _build_graph_index(self, result):
        self.graph_index.clear()
        self.graph_node_map.clear()

        fname = result.get("file_name", "분석 파일")
        graphs = self._graphs_from_result(result)
        self.graph_index[fname] = graphs

    def _graphs_from_result(self, result):
        graphs = []
        for path in result.get("graphs", {}).get("files", []):
            name = os.path.basename(path)
            if "heatmap" in name:
                gtype, title = "heatmap", "상관 히트맵"
            elif "hist" in name:
                gtype, title = "histogram", "분포 히스토그램"
            elif "scatter" in name:
                gtype, title = "scatter", "산점도"
            else:
                gtype, title = "graph", name

            graphs.append({
                "path": path,
                "type": gtype,
                "title": title,
                "source_file": result.get("file_name", "unknown")
            })
        return graphs

    def _populate_graph_tree(self):
        self.graph_tree.delete(*self.graph_tree.get_children())
        for fname, graphs in self.graph_index.items():
            root = self.graph_tree.insert("", "end", text=f"📁 {fname}", open=True)
            for g in graphs:
                node = self.graph_tree.insert(root, "end", text=f"📊 {g['title']}")
                self.graph_node_map[node] = g

    def _on_graph_selected(self, _):
        sel = self.graph_tree.selection()
        if not sel:
            return

        graph = self.graph_node_map.get(sel[0])
        if not graph:
            return

        self._show_graph(graph)
        self._highlight_graph()

    def _highlight_graph(self):
        self.preview_frame.config(
            highlightbackground="#1a73e8",
            highlightthickness=3
        )
        self.preview_frame.after(
            250,
            lambda: self.preview_frame.config(highlightthickness=0)
        )

    def _show_graph(self, graph):
        if not os.path.exists(graph["path"]):
            return

        img = Image.open(graph["path"])
        img.thumbnail((800, 500))
        self._graph_photo = ImageTk.PhotoImage(img)

        self.preview_label.config(image=self._graph_photo)
        self.info_label.config(
            text=f"{graph['title']}\n사용 파일: {graph.get('source_file')}"
        )
        self._highlight_graph()

    # ================= Insight =================
    def _render_insights(self, filter_key=None):
        self.active_insight_tag = None
        box = self.insight_box
        box.config(state="normal")
        box.delete("1.0", tk.END)
        for cat in ["summary", "correlation"]:
            if filter_key and cat != filter_key:
                continue

            items = self.result.get("insights", {}).get(cat, [])
            if not items:
                continue

            box.insert(tk.END, f"{SECTION_LABEL.get(cat, cat)}\n")
            box.insert(tk.END, "─" * 40 + "\n")

            for ins in items:
                start = box.index(tk.END)
                box.insert(tk.END, f"• {ins.get('text','')}\n")
                end = box.index(tk.END)

                tag = f"ins_{id(ins)}"
                box.tag_add(tag, start, end)

                box.tag_bind(
                    tag,
                    "<Button-1>",
                    lambda e, i=ins, t=tag: self._on_insight_clicked(i,t)
                )
                box.tag_bind(tag, "<Enter>", lambda e: box.config(cursor="hand2"))
                box.tag_bind(tag, "<Leave>", lambda e: box.config(cursor=""))

                for m in re.finditer(r"\d+(\.\d+)?%?", ins.get("text", "")):
                    s = f"{start}+{m.start()}c"
                    e = f"{start}+{m.end()}c"
                    box.tag_add("num", s, e)

            box.insert(tk.END, "\n")

        box.config(state="disabled")
        self._highlight_numbers(box)

    #===========================
    #Utils
    #===========================
    def _highlight_numbers(self, widget: tk.Text):
        content = widget.get("1.0", tk.END)
        for m in NUMBER_PATTERN.finditer(content):
            widget.tag_add(
                "number",
                f"1.0+{m.start()}c",
                f"1.0+{m.end()}c"
            )

    def _on_insight_clicked(self, insight, tag):
        box = self.insight_box
        self.active_insight = insight
        # 이전 선택 강조 제거
        if self.active_insight_tag:
            box.tag_remove(
                "active_insight",
                f"{self.active_insight_tag}.first",
                f"{self.active_insight_tag}.last"
            )

        # 현재 선택 강조
        box.tag_add(
            "active_insight",
            f"{tag}.first",
            f"{tag}.last"
        )
        self.active_insight_tag = tag
        # 기존 동작 유지
        self._update_report_sentence(insight)
        self._focus_related_graph(insight)

    def _update_report_sentence(self, insight):
        sentence = self._build_report_sentence(insight)

        self.report_text.config(state="normal")
        self.report_text.delete("1.0", tk.END)
        self.report_text.insert(tk.END, sentence)
        self._highlight_numbers(self.report_text)
        self.report_text.config(state="disabled")

    def _focus_related_graph(self, insight):
        title = insight.get("graph_title")
        if not title:
            return
        for node, g in self.graph_node_map.items():
            if g["title"] == title:
                self.graph_tree.selection_set(node)
                self.graph_tree.focus(node)
                self.graph_tree.see(node)
                self._show_graph(g)
                self._highlight_graph()  # ← 추가
                return

    def _auto_select_first_graph(self):
        for root in self.graph_tree.get_children():
            children = self.graph_tree.get_children(root)
            if children:
                self.graph_tree.selection_set(children[0])
                self._on_graph_selected(None)
                return

    def _copy_report_text(self):
        text = self.report_text.get("1.0", tk.END).strip()
        if not text:
            messagebox.showinfo("복사 실패", "복사할 문장이 없습니다.")
            return

        self.clipboard_clear()
        self.clipboard_append(text)
        messagebox.showinfo("복사 완료", "보고서 문장이 클립보드에 복사되었습니다.")

    #외부 내보내기
    def _export_pdf(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")]
        )
        if not path:
            return

        try:
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
            from reportlab.lib.styles import ParagraphStyle
            from reportlab.lib.pagesizes import A4

            # ===== 폰트 등록 =====
            FONT_PATH = resource_path("utils/font/NanumGothic.ttf")
            pdfmetrics.registerFont(TTFont("Nanum", FONT_PATH))

            # ===== PDF에 들어갈 텍스트 결정 =====
            if getattr(self, "active_insight", None):
                text = self.active_insight.get("text", "")
                title = "선택된 인사이트"
            else:
                summaries = self.result.get("insights", {}).get("summary", [])
                if summaries:
                    text = summaries[0].get("text", "")
                    title = "요약"
                else:
                    text = "분석 결과가 없습니다."
                    title = "안내"

            # ===== 문서 생성 =====
            doc = SimpleDocTemplate(
                path,
                pagesize=A4,
                rightMargin=40,
                leftMargin=40,
                topMargin=50,
                bottomMargin=40,
            )

            story = []

            # ===== 스타일 (⚠️ 여기 핵심) =====
            title_style = ParagraphStyle(
                name="TitleNanum",
                fontName="Nanum",
                fontSize=14,
                spaceAfter=12
            )

            body_style = ParagraphStyle(
                name="BodyNanum",
                fontName="Nanum",
                fontSize=10,
                leading=14
            )

            story.append(Paragraph(title, title_style))
            story.append(Spacer(1, 12))
            story.append(Paragraph(text.replace("\n", "<br/>"), body_style))

            doc.build(story)

        except Exception as e:
            messagebox.showerror("PDF 생성 실패", str(e))
            return

        # ===== 자동 열기 =====
        try:
            if sys.platform.startswith("darwin"):
                subprocess.call(["open", path])
            elif os.name == "nt":
                os.startfile(path)
            else:
                subprocess.call(["xdg-open", path])
        except Exception:
            pass

    def _export_excel(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")]
        )
        if not path:
            return

        dir_path = os.path.dirname(path)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)

        wb = Workbook()

        # Sheet 1: Summary
        ws = wb.active
        ws.title = "Summary"
        ws.append(["구분", "내용"])

        summaries = self.result.get("insights", {}).get("summary", [])
        ws.append(["요약", summaries[0].get("text", "") if summaries else "주요 변화 없음"])

        # Sheet 2: Insights
        ws2 = wb.create_sheet("Insights")
        ws2.append(["카테고리", "인사이트", "연결 그래프"])

        for cat, items in self.result.get("insights", {}).items():
            for ins in items:
                ws2.append([
                    cat,
                    ins.get("text", ""),
                    ins.get("graph_title", "")
                ])

        # Sheet 3: Graphs
        ws3 = wb.create_sheet("Graphs")
        ws3.append(["그래프 제목", "그래프 유형"])

        for graphs in self.graph_index.values():
            for g in graphs:
                ws3.append([g.get("title"), g.get("type")])

        # ✅ 이게 빠져 있었음
        wb.save(path)

        # 자동 열기
        try:
            if sys.platform.startswith("darwin"):
                subprocess.call(["open", path])
            elif os.name == "nt":
                os.startfile(path)
            else:
                subprocess.call(["xdg-open", path])
        except Exception:
            messagebox.showwarning(
                "파일 열기 실패",
                "파일은 저장되었지만 자동으로 열 수 없습니다."
            )

# =========================
# 호출부
# =========================
def on_analysis_finished(self, result: dict):
    AnalysisWindow(self.root, result)
