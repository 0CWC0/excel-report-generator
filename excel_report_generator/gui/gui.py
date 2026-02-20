# excel_report_generator/gui.py
"""
완성형 GUI 실행 스크립트 (통합판)
- 안정성(입출력 검증, 예외처리) 강화
- 모듈화된 UI 빌더
- 멀티 파일 배치 지원, MRU(최근파일), 진행률(Determinate)
- run_full_report() (서비스)와 바로 연결되는 형태
- 설정 자동 저장/복원, 결과 자동 열기 지원
"""
import matplotlib
matplotlib.use("Agg")  # 🔑 Tk 안 쓰는 백엔드
import os
import sys
import shutil
import threading
import traceback
import zipfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import List

from excel_report_generator import __version__
from excel_report_generator.AnalysisWindow import AnalysisWindow
from excel_report_generator.gui.error_presentor import present_error
from excel_report_generator.utils.logger import setup_logger

# project imports (경로/이름은 프로젝트에 맞게 조정 필요)
from excel_report_generator.core.service.report_service import run_full_report
from excel_report_generator.config.setting_manager import load_settings, save_settings
from excel_report_generator.config.settings import REPORT_DIR, RAW_DATA_DIR, GRAPH_DIR
from excel_report_generator.utils.logger import setup_logger
from excel_report_generator.utils.config_utils import load_config, save_config
from excel_report_generator.utils.file_utils import open_path
from excel_report_generator.core.models.report_optitons import ReportOptions, AnalysisOptions

logger = setup_logger(__name__)

# =========================================================
# UI 디자인 시스템 (색상, 간격, 스타일)
# =========================================================
UI = {
    "color": {
        "primary": "#2563eb",       # 메인 액션
        "primary_hover": "#1d4ed8",
        "primary_light": "#dbeafe",
        "surface": "#ffffff",
        "surface_alt": "#f8fafc",
        "border": "#e2e8f0",
        "border_strong": "#cbd5e1",
        "text": "#0f172a",
        "text_secondary": "#64748b",
        "text_muted": "#94a3b8",
        "success": "#16a34a",
        "success_light": "#dcfce7",
        "warning": "#ea580c",
        "warning_light": "#ffedd5",
        "error": "#dc2626",
        "error_light": "#fee2e2",
    },
    "space": {
        "xs": 4,
        "sm": 8,
        "md": 12,
        "lg": 16,
        "xl": 20,
        "xxl": 24,
    },
    "radius": 6,  # 카드/버튼 라운드 느낌 (ttk 한계로 일부만 적용)
}


class FullReportGUI():
    """
    통합 GUI 클래스 — UX polish 완료 버전
    lock_ui 유지 / 구조 변경 없음
    """
    MRU_LIMIT = 8
    def __init__(self, root: tk.Tk, dark_mode: bool = True):
        self.root = root
        self.dark_mode = False  # 다크 모드 기본 해제 (밝은 테마)
        self.logger = setup_logger(__name__)

        import queue
        self.process_queue = queue.Queue()
        self._preview_numeric_count = 0
        self.tabs: ttk.Notebook | None=None

        # window
        self.root.title("Excel 자동 리포트 생성기")
        self.root.geometry("900x800")  # 더 넓은 화면
        self.root.minsize(850, 750)
        
        # 창 중앙 배치 (선택사항)
        try:
            self.root.update_idletasks()
            width = self.root.winfo_width()
            height = self.root.winfo_height()
            x = (self.root.winfo_screenwidth() // 2) - (width // 2)
            y = (self.root.winfo_screenheight() // 2) - (height // 2)
            self.root.geometry(f"{width}x{height}+{x}+{y}")
        except Exception:
            pass

        # state values
        self.RUN_IDLE = "대기 상태 "
        self.RUN_PREPARING = "파일/옵션 점검중 "
        self.RUN_RUNNING = "분석/그래프 생성중 "
        self.RUN_FINISHED = "작업 완료 "
        self.RUN_ERROR = "오류 발생 "
        self.RUN_STOPPED = "사용자 중"

        # config / settings
        self.settings = load_settings() or {}
        self.config = load_config() or {}

        # state
        self._worker_thread = None
        self._stop_requested = False
        self._last_results = []
        self._graph_index: dict[str, list[str]] = {}
        self._insight_tag_to_line: dict[str, str] = {}
        self._active_insight_key: str | None = None
        self._insight_context_menu: tk.Menu | None = None

        #graph tap
        self.graph_tab = None
        self.graph_tab_index=None

        #history
        self._result_history = []

        # tk variables
        self.input_files = []
        self.input_file_var = tk.StringVar(value=self.config.get("last_file", ""),master=self.root)
        self.output_dir_var = tk.StringVar(value=self.config.get("last_output", REPORT_DIR),master=self.root)
        self.graph_mode_var = tk.StringVar(value=self.config.get("last_graph_mode", "combined"),master=self.root)
        self.log_level_var = tk.StringVar(value=self.config.get("last_log_level", "INFO"),master=self.root)
        self.auto_open_var = tk.BooleanVar(value=self.settings.get("auto_open", True),master=self.root)
        self.include_chart_var = tk.BooleanVar(value=self.settings.get("include_charts", True),master=self.root)
        self.columns_var = tk.StringVar(
            value=self.config.get("last_columns", ""),master=self.root
        )
        self.analysis_depth_var = tk.StringVar(
            value="기본",master=self.root
        )

        self.open_target_var = tk.StringVar(value="요약 파일만",master=self.root)
        self.opts_visible = False

        self.mru_files = list(self.config.get("mru_files", []))[: self.MRU_LIMIT]

        # 샘플 파일이 없으면 자동 생성
        self._ensure_sample_files()

        self._apply_theme()
        self._build_ui()

        self._refresh_mru_listbox()
        self._restore_last_state()

        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.append_log("앱 시작 — 준비 완료")


    # =====================================================
    # UX core
    # =====================================================
    def _lock_ui(self, running: bool):
        state = "disabled" if running else "normal"
        self.run_button.config(state=state)
        self.hero_run_btn.config(state=state)
        try:
            self.mru_listbox.config(state=state)
        except Exception:
            pass

        self.hero_run_btn.config(
            text="리포트 생성 중…" if running else "리포트 즉시 만들기"
        )

    def _set_run_state(self, state: str, message: str | None = None):
        """
        실행 상태에 따른 UX 표현 전담
        lock_ui 자체는 건드리지 않음
        """

        self.current_state = state

        if state == self.RUN_IDLE:
            self._lock_ui(False)
            self.progress.stop()
            self.progress["value"] = 0
            self.hero_run_btn.config(text="리포트 즉시 만들기")
            self.status_lbl.config(text=message or "대기 중")

        elif state == self.RUN_PREPARING:
            self._lock_ui(True)
            self.progress.start(10)
            self.hero_run_btn.config(text="준비 중…")
            self.status_lbl.config(text=message or "입력 파일과 옵션을 확인하는 중입니다")

        elif state == self.RUN_RUNNING:
            self._lock_ui(True)
            self.progress.start(10)
            self.hero_run_btn.config(text="리포트 생성 중…")
            self.status_lbl.config(text=message or "데이터 분석 및 그래프를 생성하고 있습니다")

        elif state == self.RUN_FINISHED:
            self._lock_ui(False)
            self.progress.stop()
            self.progress["value"] = 100
            self.hero_run_btn.config(text="리포트 다시 만들기")
            self.status_lbl.config(text=message or "리포트 생성이 완료되었습니다")

        elif state == self.RUN_STOPPED:
            self._lock_ui(False)
            self.progress.stop()
            self.hero_run_btn.config(text="다시 실행")
            self.status_lbl.config(text=message or "사용자에 의해 중단되었습니다")

        elif state == self.RUN_ERROR:
            self._lock_ui(False)
            self.progress.stop()
            self.hero_run_btn.config(text="다시 시도")
            self.status_lbl.config(text=message or "오류가 발생했습니다. 로그를 확인하세요")

    def _set_status(self, text: str):
        self.status_lbl.config(text=text)

    # =====================================================
    # Message helpers (macOS-safe)
    # =====================================================
    def _show_message(self, level: str, title: str, message: str):
        """
        macOS에서 Tk messagebox가 NSAlert와 충돌하면서 크래시 나는 문제를 피하기 위해
        - macOS: 로그 + 상태 라벨만 갱신
        - 그 외 OS: 기존 messagebox 사용
        """
        # macOS: 팝업 대신 로그/상태 표시만
        if sys.platform == "darwin":
            prefix = "[INFO]"
            if level == "ERROR":
                prefix = "[ERROR]"
            elif level == "WARN":
                prefix = "[WARN]"
            self.append_log(f"{prefix} {title}: {message}")

            if level == "ERROR":
                # 치명적 에러는 상태바에 반영
                self._set_run_state(self.RUN_ERROR, message)
            elif level == "WARN":
                self._set_status(message)
            return

        # 기타 OS에서는 기존 behavior 유지
        if level == "ERROR":
            messagebox.showerror(title, message)
        elif level == "WARN":
            messagebox.showwarning(title, message)
        else:
            messagebox.showinfo(title, message)

    # =====================================================
    # Theme
    # =====================================================
    def _apply_theme(self):
        c = UI["color"]
        s = UI["space"]
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        # 플랫폼별 폰트 선택 (ttk는 단일 폰트만 제대로 처리)
        import platform
        system = platform.system()
        if system == "Darwin":
            base_font_name = "SF Pro Display"
            header_font_name = "SF Pro Display"
            button_font_name = "SF Pro Display"
        elif system == "Windows":
            base_font_name = "Malgun Gothic"
            header_font_name = "Malgun Gothic"
            button_font_name = "Malgun Gothic"
        else:
            base_font_name = "Arial"
            header_font_name = "Arial"
            button_font_name = "Arial"

        base_font = (base_font_name, 10)
        header_font = (header_font_name, 18, "bold")
        button_font = (button_font_name, 11, "bold")
        caption_font = (base_font_name, 9)

        # 기본
        style.configure("TButton", padding=(s["md"], s["sm"]), font=base_font)
        style.configure("TLabel", font=base_font)
        style.configure("Header.TLabel", font=header_font, foreground=c["text"])
        style.configure("Subheader.TLabel", font=(base_font_name, 11), foreground=c["text_secondary"])
        style.configure("Caption.TLabel", font=caption_font, foreground=c["text_muted"])
        style.configure("TEntry", font=base_font, padding=(s["sm"], s["xs"]), fieldbackground=c["surface"])
        style.configure("TProgressbar", thickness=12, background=c["primary"], troughcolor=c["border"])
        
        # CTA 버튼
        style.configure("Primary.TButton",
                       padding=(s["lg"], s["md"]),
                       font=button_font,
                       background=c["primary"],
                       foreground="white",
                       borderwidth=0,
                       focuscolor="none")
        style.map("Primary.TButton",
                  background=[("active", c["primary_hover"]), ("pressed", c["primary_hover"])])
        
        # 세컨더리 버튼
        style.configure("Secondary.TButton",
                       padding=(s["md"], s["sm"]),
                       font=base_font,
                       background=c["surface_alt"],
                       foreground=c["text"])
        style.map("Secondary.TButton",
                  background=[("active", c["border"]), ("pressed", c["border_strong"])])
        
        # 결과 상태 라벨
        style.configure("Result.Success.TLabel", foreground=c["success"], font=(base_font_name, 10, "bold"))
        style.configure("Result.Warn.TLabel", foreground=c["warning"], font=(base_font_name, 10, "bold"))
        style.configure("Result.Error.TLabel", foreground=c["error"], font=(base_font_name, 10, "bold"))
        
        # 카드형 Labelframe (섹션 구분)
        style.configure("Card.TLabelframe", padding=s["lg"], relief="flat")
        style.configure("Card.TLabelframe.Label", font=(base_font_name, 10, "bold"), foreground=c["text"])
        style.configure("TLabelframe", padding=s["md"], relief="flat")
        style.configure("TLabelframe.Label", font=(base_font_name, 10, "bold"), foreground=c["text_secondary"])
        
        style.configure("TCombobox", padding=(s["sm"], s["xs"]), font=base_font)
        style.configure("TCheckbutton", font=base_font)

        # Notebook 탭
        style.configure("TNotebook", background=c["surface_alt"])
        style.configure("TNotebook.Tab", padding=(s["md"], s["sm"]), font=base_font)
        style.map("TNotebook.Tab", background=[("selected", c["surface"])], expand=[("selected", [1, 1, 1, 0])])

        if self.dark_mode:
            self.root.configure(bg="#1e1e1e")
            style.configure("TFrame", background="#1e1e1e")
            style.configure("TLabel", background="#1e1e1e", foreground="#e0e0e0")
            style.configure("TLabelframe", background="#2a2a2a", foreground="#e0e0e0")
            style.configure("TLabelframe.Label", background="#2a2a2a", foreground="#ffffff")
        else:
            self.root.configure(bg=c["surface_alt"])
            style.configure("TFrame", background=c["surface_alt"])
            style.configure("TLabel", background=c["surface_alt"], foreground=c["text"])
            style.configure("TLabelframe", background=c["surface"], foreground=c["text"])
            style.configure("Card.TLabelframe", background=c["surface"])
            style.configure("Card.TLabelframe.Label", background=c["surface"], foreground=c["text"])


    # =====================================================
    # UI assembly
    # =====================================================
    def _build_ui(self):

        # =========================
        # Root container
        # =========================
        root_container = ttk.Frame(self.root)
        root_container.pack(fill="both", expand=True)

        # =========================
        #  Main UI area (나머지 전부)
        # =========================
        self.main_area = ttk.Frame(root_container)
        self.main_area.pack(fill="both", expand=True)

        self._build_header(self.main_area)
        self._build_summary_panel(self.main_area)
        self._build_main_area(self.main_area)
        self._build_run_controls(self.main_area)
        self._build_status_bar(self.main_area)


    # =========================
    # Header
    # =========================
    def _build_header(self, parent):
        sp = UI["space"]
        c = UI["color"]
        # 상단 액센트 바 (tk로 색상 라인)
        accent = tk.Frame(parent, height=4, bg=c["primary"], cursor="")
        accent.pack(fill="x")

        hero = ttk.Frame(parent, padding=(sp["xl"], sp["lg"]))
        hero.pack(fill="x", padx=sp["xl"], pady=(sp["md"], sp["sm"]))

        title_frame = ttk.Frame(hero)
        title_frame.pack(fill="x", pady=(0, sp["sm"]))
        ttk.Label(title_frame, text="Excel 자동 리포트 생성기", style="Header.TLabel").pack(anchor="w")

        ttk.Label(hero, text="엑셀 파일을 넣으면 핵심 인사이트와 그래프를 자동으로 정리해드립니다", style="Subheader.TLabel").pack(anchor="w", pady=(0, sp["xs"]))

        ttk.Label(hero, text="사용 순서: ① 파일 선택 → ② 옵션 확인 → ③ 리포트 생성", style="Caption.TLabel").pack(anchor="w", pady=(0, sp["md"]))

        btn_row = ttk.Frame(hero)
        btn_row.pack(anchor="w", pady=(0, 0))
        self.hero_run_btn = ttk.Button(btn_row, text="리포트 즉시 만들기", command=self.start_report, style="Primary.TButton")
        self.hero_run_btn.pack(side="left", padx=(0, sp["sm"]))
        ttk.Button(btn_row, text="도움말 / 정보", command=self._show_about_dialog, style="Secondary.TButton").pack(side="left")

    # =========================
    # Result summary (카드 스타일)
    # =========================
    def _build_summary_panel(self, parent):
        sp = UI["space"]
        frame = ttk.LabelFrame(parent, text="결과 요약", padding=(sp["lg"], sp["md"]), style="Card.TLabelframe")
        frame.pack(fill="x", padx=sp["xl"], pady=(0, sp["md"]))

        self.result_label = ttk.Label(
            frame,
            text="아직 분석 결과가 없습니다.\n엑셀 파일을 선택하고 리포트를 생성해주세요.",
            justify="left",
            wraplength=700,
            style="Subheader.TLabel" if not self.dark_mode else "TLabel"
        )
        self.result_label.pack(fill="x")

        btn_row = ttk.Frame(frame)
        btn_row.pack(fill="x", pady=(sp["md"], 0))
        ttk.Button(btn_row, text="리포트 폴더 열기", command=self._open_report_folder, style="Secondary.TButton").pack(side="left", padx=(0, sp["sm"]))
        ttk.Button(btn_row, text="그래프 폴더 열기", command=self._open_graph_folder, style="Secondary.TButton").pack(side="left")

    # =========================
    # Main area
    # =========================
    def _build_main_area(self, parent):
        sp = UI["space"]
        container = ttk.Frame(parent, padding=sp["md"])
        container.pack(fill="both", expand=True, padx=sp["lg"])

        # LEFT (expand)
        left = ttk.Frame(container)
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))

        # RIGHT (fixed)
        right = ttk.Frame(container, width=260)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        self._build_left_stack(left)
        self._build_right_options(right)

        tabs_container = ttk.Frame(parent, padding=(0, sp["xs"]))
        tabs_container.pack(fill="both", expand=True)
        self._build_tabs(tabs_container)

    def _build_left_stack(self, parent):
        self._build_file_selector(parent)
        self._build_preview_panel(parent)
        self._build_mru(parent)

    # =========================
    # File selector (카드형)
    # =========================
    def _build_file_selector(self, parent):
        sp = UI["space"]
        frm = ttk.LabelFrame(parent, text="입력 파일", padding=sp["lg"], style="Card.TLabelframe")
        frm.pack(fill="x", pady=(0, sp["md"]))

        row = ttk.Frame(frm)
        row.pack(fill="x")
        entry = ttk.Entry(row, textvariable=self.input_file_var)
        entry.pack(side="left", fill="x", expand=True, padx=(0, sp["sm"]))
        ttk.Button(row, text="파일 선택", command=self._select_files, style="Secondary.TButton").pack(side="left", padx=(0, sp["sm"]))
        ttk.Button(row, text="지우기", command=self._clear_selected_files, style="Secondary.TButton").pack(side="left")

        self.selected_count_lbl = ttk.Label(frm, text="선택된 파일: 0개", style="Caption.TLabel")
        self.selected_count_lbl.pack(anchor="w", pady=(sp["sm"], 0))

    # =========================
    # Preview (카드형)
    # =========================
    def _build_preview_panel(self, parent):
        sp = UI["space"]
        frame = ttk.LabelFrame(parent, text="파일 미리보기", padding=sp["lg"], style="Card.TLabelframe")
        frame.pack(fill="x", pady=(0, sp["md"]))

        self.preview_lbl = ttk.Label(frame, text="파일을 선택하면 미리보기가 표시됩니다.", justify="left", style="Caption.TLabel", wraplength=420)
        self.preview_lbl.pack(anchor="w")

    # =========================
    # MRU
    # =========================
    def _build_mru(self, parent):
        sp = UI["space"]
        c = UI["color"]
        frm = ttk.LabelFrame(parent, text="최근 사용 파일", padding=sp["sm"], style="Card.TLabelframe")
        frm.pack(fill="x", expand=False, pady=(0, sp["xs"]))

        import platform
        if platform.system() == "Darwin":
            listbox_font = ("SF Pro Display", 9)
        elif platform.system() == "Windows":
            listbox_font = ("Segoe UI", 9)
        else:
            listbox_font = ("Arial", 9)

        self.mru_listbox = tk.Listbox(
            frm, font=listbox_font, height=4,
            bg=c["surface"] if not self.dark_mode else "#2a2a2a",
            fg=c["text"] if not self.dark_mode else "#e0e0e0",
            selectbackground=c["primary"],
            selectforeground="white",
            highlightthickness=0,
        )
        self.mru_listbox.pack(fill="x")
        self.mru_listbox.bind("<<ListboxSelect>>", self._on_mru_select)

    # =========================
    # Right options (카드형)
    # =========================
    def _build_right_options(self, parent):
        sp = UI["space"]
        frm = ttk.LabelFrame(parent, text="옵션", padding=sp["lg"], style="Card.TLabelframe")
        frm.pack(fill="x")

        ttk.Checkbutton(frm, text="차트 생성", variable=self.include_chart_var).grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, sp["md"]))
        ttk.Label(frm, text="분석 깊이").grid(row=2, column=0, sticky="w", pady=(0, sp["sm"]))
        depth_combo = ttk.Combobox(
            frm,
            textvariable=self.analysis_depth_var,
            values=["빠름 (요약 위주)", "기본", "자세히 (상관·분포 강조)"],
            state="readonly",
            width=20,
        )
        depth_combo.grid(row=2, column=1, sticky="ew", padx=(sp["sm"], 0), pady=(0, sp["sm"]))
        ttk.Label(frm, text="분석 깊이에 따라 인사이트·그래프 종류가 달라집니다.", style="Caption.TLabel", wraplength=220, justify="left").grid(row=3, column=0, columnspan=2, sticky="w", pady=(0, 0))

    # =========================
    # Run controls
    # =========================
    def _build_run_controls(self, parent):
        sp = UI["space"]
        frm = ttk.Frame(parent, padding=(sp["xl"], sp["md"]))
        frm.pack(fill="x", padx=sp["xl"], pady=(0, sp["sm"]))

        self.run_button = ttk.Button(frm, text="리포트 생성", command=self.start_report, style="Primary.TButton")
        self.run_button.pack(side="left", fill="x", expand=True, padx=(0, sp["sm"]))
        ttk.Button(frm, text="중단", command=self.request_stop, style="Secondary.TButton").pack(side="left")

    # =========================
    # Status bar
    # =========================
    def _build_status_bar(self, parent):
        sp = UI["space"]
        c = UI["color"]
        frm = ttk.Frame(parent, padding=(sp["xl"], sp["md"]))
        frm.pack(fill="x", padx=sp["xl"], pady=(0, sp["md"]))

        self.progress = ttk.Progressbar(frm, mode="determinate", length=400)
        self.progress.pack(fill="x", pady=(0, sp["sm"]))

        self.status_lbl = ttk.Label(frm, text="파일을 기다리고 있어요", style="Caption.TLabel")
        self.status_lbl.pack(anchor="w")
    # =========================
    # Tabs
    # =========================
    def _build_tabs(self, parent):
        sp = UI["space"]
        c = UI["color"]
        self.tabs = ttk.Notebook(parent)
        self.tabs.pack(fill="both", expand=True, padx=sp["lg"], pady=(sp["sm"], sp["md"]))

        log_tab = ttk.Frame(self.tabs)
        self.tabs.add(log_tab, text="  로그  ")

        import platform
        if platform.system() == "Darwin":
            log_font = ("SF Mono", 9)
        elif platform.system() == "Windows":
            log_font = ("Consolas", 9)
        else:
            log_font = ("Courier New", 9)

        self.log_box = tk.Text(
            log_tab,
            wrap="word",
            font=log_font,
            bg=c["surface"] if not self.dark_mode else "#1e1e1e",
            fg=c["text"] if not self.dark_mode else "#e0e0e0",
            insertbackground=c["primary"],
        )
        self.log_box.pack(fill="both", expand=True, padx=sp["sm"], pady=sp["sm"])

    def _create_scrollable_tab(self, parent):
        container = ttk.Frame(parent)
        container.pack(fill="both", expand=True)

        canvas = tk.Canvas(container, highlightthickness=0)
        canvas.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        scrollbar.pack(side="right", fill="y")

        canvas.configure(yscrollcommand=scrollbar.set)

        inner = ttk.Frame(canvas)
        canvas.create_window((0, 0), window=inner, anchor="nw")

        def _on_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        inner.bind("<Configure>", _on_configure)

        return inner

    #update
    def _update_preview(self, path: str):
        """
        선택된 파일 1개 기준 미리보기 정보 갱신
        - 행/열 수
        - 숫자 컬럼 개수
        - 컬럼 샘플
        - 실행 가능 여부 판단 트리거
        """
        try:
            import pandas as pd

            if path.lower().endswith((".xls", ".xlsx")):
                df = pd.read_excel(path)
            else:
                df = pd.read_csv(path)

            rows, cols = df.shape
            numeric_cols = df.select_dtypes(include="number").columns.tolist()
            self._preview_numeric_count = len(numeric_cols)

            col_sample = ", ".join(df.columns[:5])
            if cols > 5:
                col_sample += " ..."

            preview_text = (
                f"행 수: {rows:,}개\n"
                f"열 수: {cols}개\n"
                f"숫자 컬럼: {self._preview_numeric_count}개\n"
                f"컬럼 예시: {col_sample}"
            )

            self.preview_lbl.config(text=preview_text)

        except Exception as e:
            self._preview_numeric_count = 0
            self.preview_lbl.config(
                text=(
                    "미리보기를 불러올 수 없습니다.\n"
                    "파일 형식 또는 내용에 문제가 있습니다."
                )
            )

        finally:
            # 항상 실행 버튼 상태 갱신
            self._update_run_button_state()

    def _update_run_button_state(self):
        """
        현재 입력 파일 + 미리보기 결과 기준으로
        실행 버튼 활성/비활성 제어
        """
        can_run = bool(self.input_files) and self._preview_numeric_count > 0

        state = "normal" if can_run else "disabled"

        self.run_button.config(state=state)
        self.hero_run_btn.config(state=state)

        if not self.input_files:
            self.status_lbl.config(text="파일을 선택해 주세요.")
        elif self._preview_numeric_count == 0:
            self.status_lbl.config(text="숫자 데이터가 없어 분석할 수 없습니다.")
        else:
            self.status_lbl.config(text="실행할 준비가 되었습니다.")

    def _open_path(self, path):
        if not path or not os.path.exists(path):
            return
        import subprocess, sys
        if sys.platform.startswith("win"):
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.call(["open", path])
        else:
            subprocess.call(["xdg-open", path])

    #그래프 인덱스 생성
    def _build_graph_index(self, graph_files: list[str]) -> dict:
        """
        파일명 기반 그래프 인덱스
        예: colA_vs_colB_scatter.png → ("colA", "colB")
        """
        index = {}

        for path in graph_files:
            name = os.path.basename(path)
            try:
                key = os.path.splitext(name)[0]  # 파일명 자체
                index.setdefault(key, []).append(path)
            except ValueError:
                continue
        return index

    # ---------------------------
    # MRU helpers
    # ---------------------------
    def _refresh_mru_listbox(self):
        try:
            self.mru_listbox.delete(0, tk.END)
            for p in self.mru_files:
                self.mru_listbox.insert(tk.END, p)
        except Exception:
            logger.exception("refresh_mru failed")

    def _add_to_mru(self, path: str):
        if not path:
            return
        if path in self.mru_files:
            self.mru_files.remove(path)
        self.mru_files.insert(0, path)
        self.mru_files = self.mru_files[: self.MRU_LIMIT]
        try:
            self.config["mru_files"] = self.mru_files
            save_config(self.config)
        except Exception:
            logger.exception("save_config failed when updating MRU")
        self._refresh_mru_listbox()

    def _on_mru_select(self, event):
        sel = self.mru_listbox.curselection()
        if not sel:
            return
        path = self.mru_listbox.get(sel[0])
        self._add_selected_file(path)

    def _clear_mru(self):
        self.mru_files = []
        try:
            self.config["mru_files"] = []
            save_config(self.config)
        except Exception:
            logger.exception("clear mru save_config failed")
        self._refresh_mru_listbox()

    def _mru_load_all(self):
        for p in self.mru_files:
            if os.path.exists(p):
                self._add_selected_file(p)

    # ---------------------------
    # File selection / management
    # ---------------------------
    def _select_files(self):
        initial_dir = RAW_DATA_DIR if os.path.isdir(RAW_DATA_DIR) else os.getcwd()
        paths = filedialog.askopenfilenames(
            title="엑셀 파일 선택",
            initialdir=initial_dir,
            filetypes=[
                ("Excel files", "*.xlsx *.xls"),
                ("All types", "*.xlsx *.xls *.csv"),
                ("CSV files", "*.csv"),
            ],
        )
        if not paths:
            return
        for p in paths:
            self._add_selected_file(p)

    def _add_selected_file(self, path: str):
        if not path or not os.path.exists(path):
            self._show_message("WARN", "파일 없음", f"파일이 존재하지 않습니다:\n{path}")
            return
        if path in self.input_files:
            return
        self.input_files.append(path)
        self.input_file_var.set("; ".join(self.input_files))
        self.selected_count_lbl.config(text=f"선택된 파일: {len(self.input_files)}개")
        self._add_to_mru(path)
        self.run_button.config(state="normal")
        self.hero_run_btn.config(state="normal")
        self._update_preview(path)

    def _clear_selected_files(self):
        self.input_files = []
        self.input_file_var.set("")
        self.selected_count_lbl.config(text="선택된 파일: 0개")
        self.run_button.config(state="disabled")
        self.hero_run_btn.config(state="disabled")
        self._update_run_button_state()

    # ---------------------------
    # Output folder
    # ---------------------------
    def _select_output_dir(self):
        folder = filedialog.askdirectory(title="저장 폴더 선택")
        if folder:
            self.output_dir_var.set(folder)

    # ---------------------------
    # Execution control
    # ---------------------------
    def request_stop(self):
        if self._worker_thread and self._worker_thread.is_alive():
            self._stop_requested = True
            self.append_log("종료 요청됨: 현재 파일 처리 완료 후 중단합니다.")

    def start_report(self):
        self._set_run_state(
            self.RUN_RUNNING,
            "리포트를 생성 중입니다. 잠시만 기다려주세요…"
        )
        graph_mode = "on" if self.include_chart_var.get() else "none"
        open_map = {
            "보고서 생성 작업 실행": "on",
            "아무 것도 열지 않음": "none",
        }
        depth_map = {
            "빠름 (요약 위주)": "fast",
            "기본": "basic",
            "자세히 (상관·분포 강조)": "deep"
        }
        analyic_depth = depth_map.get(
            self.analysis_depth_var.get(),
            "basic"
        )
        options = ReportOptions(
            output_dir=self.output_dir_var.get().strip() or None,
            open_target=open_map.get(self.open_target_var.get(), "summary"),
            analysis=AnalysisOptions(depth=analyic_depth)
        )

        # 🔹 나중에 결과 처리용으로 보관
        self._current_options = options

        self.status_lbl.config(
            text = "리포트를 생성 중입니다, 잠시만 기다려주세요.",
        )
        if self._worker_thread and self._worker_thread.is_alive():
            self._show_message("WARN", "작업중입니다.", "이미 작업이 실행중입니다")
            return

        # ensure at least one file
        if not self.input_files:
            single = self.input_file_var.get().strip()
            if single:
                if os.path.exists(single):
                    self._add_selected_file(single)
                else:
                    self._show_message("ERROR", "오류", "파일을 다시 확인해주세요")
                    return
            else:
                self._show_message("ERROR", "오류", "엑셀 파일을 선택해주세요!.")
                return

        log_level = self.log_level_var.get() or "INFO"

        # logger level: using named levels if implemented in utils.logger
        try:
            level = getattr(logger, log_level)
            logger.setLevel(level)
            for h in logger.handlers:
                h.setLevel(level)
        except Exception:
            logger.setLevel("INFO")

        # prepare UI
        total = len(self.input_files)
        self.progress["value"] = 0
        self.progress["maximum"] = total
        self.progress.start(10)
        self.run_button.config(state="disabled")
        self._stop_requested = False
        self._last_results = []
        self.append_log(f"일괄 작업 시작: 파일 수={total}")

        # start worker
        self._worker_thread = threading.Thread(
            target=self._worker_task,
            args=(list(self.input_files),options),
            daemon=True,
        )
        self._worker_thread.start()
        self._check_thread()

    def _worker_task(self, files: List[str], base_options: ReportOptions):
        for i, fpath in enumerate(files, start=1):
            if self._stop_requested:
                self.append_log("사용자 요청에 의해 중단합니다.")
                break

            try:
                self.append_log(
                    f"{i} / {len(files)}번째 파일 처리중."
                )
                self.root.after(
                    0,
                    lambda: self._set_run_state(
                        self.RUN_RUNNING,
                        "데이터를 분석하고 리포트를 생성 중입니다…"
                    )
                )
                file_name=os.path.basename(fpath)
                dst = os.path.join(RAW_DATA_DIR, file_name)

                #유저의 디렉토리에 파일 없을 시 가져와서 복사
                if not os.path.exists(dst):
                    shutil.copy2(fpath, dst)
                options = base_options.with_file(file_name)
                result = run_full_report(file_name, options)

                self._last_results.append(result)
                self.root.after(0, self._update_progress, result)
                self._add_to_mru(fpath)

                logger.debug("file_name=%s", file_name)
                logger.debug("options.input_file=%s", options.input_file)

            except Exception as e:
                tb = traceback.format_exc()
                logger.exception("파일 처리 중 예외 발생")
                self.root.after(0, self._on_error, str(e), tb)

        self.root.after(0, self._worker_finished, self._last_results)

    def _open_graph_for(self, key: str):
        files = self._graph_index.get(key, [])
        if not files:
            return

        for path in files:
            try:
                open_path(path)
            except Exception:
                logger.warning(f"graph open failed: {path}")

    def _update_progress(self, *args):
        """
        파일 1개 처리 완료 시점의 UI 반영
        - 성공 / 경고 / 실패 로그
        - 진행률 증가
        """
        result = None
        for arg in args:
            if isinstance(arg, dict):
                result = arg
                break

        if result is None:
            self.logger.warning("_update_progress skipped: no result dict")
            return

        file_name = result.get("file_name", "알 수 없는 파일")

        # ---------- 로그 분기 ----------
        if not result.get("success"):
            # 실패
            msg = result["errors"][0] if result.get("errors") else "분석 실패"
            self.append_log(f"[실패] {file_name} — {msg}")

        elif result.get("warnings"):
            # 성공 + 경고
            self.append_log(f"[완료(경고)] {file_name}")
            for w in result["warnings"]:
                self.append_log(f"   - {w}")

        else:
            # 완전 성공
            graph_cnt = len(result.get("graphs", {}).get("files", []))
            self.append_log(
                f"[완료] {file_name} (그래프 {graph_cnt}개 생성)"
            )

        if result.get("errors"):
            err = result["errors"][0]
            ui = present_error(err)

            self.append_log(f"[오류] {ui['title']}: {ui['message']}")

            if ui["level"] == "error":
                msg = ui["message"] + (f"\n\n{ui['hint']}" if ui.get("hint") else "")
                self._show_message("ERROR", ui["title"], msg)

        # ---------- 진행률 ----------
        try:
            self.progress["value"] += 1
        except Exception:
            pass

        # ---------- 상태 메시지 ----------
        self._set_run_state(
            self.RUN_RUNNING,
            f"{self.progress['value']} / {self.progress['maximum']} 파일 처리 완료"
        )

    def _worker_finished(self, results: list[dict]):
        """
        워커 스레드 종료 후 UI 최종 반영
        - 전체 결과 요약
        - 마지막 결과 상세 표시
        - 상태 복구
        """
        # 진행 상태 정리
        self.progress.stop()

        if not results:
            self._set_run_state(
                self.RUN_ERROR,
                "처리된 결과가 없습니다."
            )
            return

        # ---------- 결과 요약 ----------
        total = len(results)
        success_cnt = sum(1 for r in results if r.get("success"))
        fail_cnt = total - success_cnt

        # 요약 로그
        self.append_log(
            f"작업 완료: 총 {total}개 / 성공 {success_cnt} / 실패 {fail_cnt}"
        )

        # ---------- 결과 요약 라벨 ----------
        try:
            self._render_result_label(results)
        except Exception as e:
            logger.exception("결과 요약 렌더링 실패")
            self.append_log(f"[경고] 결과 요약 표시 실패: {e}")

        # ---------- 마지막 결과 상세 ----------
        last_result = results[-1]

        # 에러가 있는 경우 → 사용자 메시지 표시
        if last_result.get("errors"):
            from excel_report_generator.gui.error_presentor import present_error

            err = last_result["errors"][0]
            ui = present_error(err)

            self.append_log(f"[오류] {ui['title']}: {ui['message']}")

            if ui["level"] == "error":
                msg = ui["message"] + (f"\n\n{ui['hint']}" if ui.get("hint") else "")
                self._show_message("ERROR", ui["title"], msg)

        # 분석 성공한 경우 → 상세 창
        elif last_result.get("success"):
            try:
                self._on_analysis_finished(last_result)
            except Exception as e:
                logger.exception("AnalysisWindow 생성 실패")
                self.append_log(f"[경고] 분석 결과 창 생성 실패: {e}")

        # ---------- 상태 복구 ----------
        self._set_run_state(
            self.RUN_FINISHED,
            "리포트 생성이 완료되었습니다."
        )

    def _on_analysis_finished(self, result: dict):
        """
        run_full_report() 결과 dict 기준
        GUI 메시지 + AnalysisWindow 분기
        """
        # ❶ 분석 실패 (errors 존재 or success=False)
        if not result.get("success"):
            msg = result["errors"][0] if result.get("errors") else "분석을 완료할 수 없습니다."
            self._show_message(
                "ERROR",
                "분석 실패",
                f"{msg}\n\n자세한 내용은 로그를 확인하세요.",
            )
            return

        # ❷ 성공 + 경고 있음
        if result.get("warnings"):
            warning_text = "\n".join(f"- {w}" for w in result["warnings"])
            self._show_message(
                "WARN",
                "분석 완료 (일부 제한)",
                "분석은 완료되었으나 일부 제한 사항이 있습니다.\n\n"
                f"{warning_text}",
            )

        # ❸ AnalysisWindow는 분석 성공 시에만
        if hasattr(self, "analysis_window") and self.analysis_window.winfo_exists():
            self.analysis_window.lift()
        else:
            self.analysis_window = AnalysisWindow(parent=self.root, result=result)

    def _render_result_label(self, results: list[dict]):
        total = len(results)
        success_cnt = sum(1 for r in results if r.get("success"))
        fail_cnt = total - success_cnt

        any_error = any(r.get("errors") for r in results)
        any_graph = any(r.get("graphs", {}).get("files") for r in results)
        any_summary = any(r.get("summary_path") for r in results)

        if any_error and success_cnt == 0:
            style = "Result.Error.TLabel"
            headline = "보고서를 생성하지 못했습니다."
        elif fail_cnt > 0:
            style = "Result.Warn.TLabel"
            headline = "일부 파일만 보고서가 생성되었습니다."
        else:
            style = "Result.Success.TLabel"
            headline = "모든 보고서가 정상적으로 생성되었습니다."
        lines = [
            headline,
            "",
            f"처리 파일: {total}개",
            f"성공: {success_cnt}개  |  실패: {fail_cnt}개",
            "",
            f"요약 보고서: {'생성됨' if any_summary else '없음'}",
            f"그래프: {'생성됨' if any_graph else '없음'}",
            "",
            "자세한 분석 결과와 그래프는 아래 탭에서 확인할 수 있습니다."
        ]


        self.result_label.config(
            text="\n".join(lines),
            style=style,
        )

    # ---------------------------
    # ZIP results
    # ---------------------------
    def _zip_last_results(self):
        if not self._last_results:
            messagebox.showinfo("정보", "최근 생성된 결과가 없습니다.")
            return
        save_path = filedialog.asksaveasfilename(title="ZIP으로 저장", defaultextension=".zip", filetypes=[("ZIP files", "*.zip")])
        if not save_path:
            return
        try:
            with zipfile.ZipFile(save_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for res in self._last_results:
                    sp = res.get("summary_path")
                    if sp and os.path.exists(sp):
                        zf.write(sp, os.path.join("summaries", os.path.basename(sp)))
                    gdir = res.get("graphs_dir")
                    if gdir and os.path.isdir(gdir):
                        for rootp, _, files in os.walk(gdir):
                            for fname in files:
                                if fname.lower().endswith((".png", ".jpg", ".jpeg")):
                                    fpath = os.path.join(rootp, fname)
                                    arcname = os.path.join("graphs", os.path.relpath(fpath, gdir))
                                    zf.write(fpath, arcname)
            messagebox.showinfo("완료", f"ZIP 저장 완료: {save_path}")
            open_path(save_path)
        except Exception as e:
            logger.exception("zip_last_results failed")
            messagebox.showerror("오류", f"ZIP 생성 실패: {e}")

    # ---------------------------
    # Logging helpers
    # ---------------------------
    def append_log(self, msg: str):
        try:
            self.log_box.configure(state="normal")
            self.log_box.insert(tk.END, msg + "\n")
            self.log_box.see(tk.END)
            self.log_box.configure(state="disabled")
        except Exception:
            logger.exception("Failed to append log")
        logger.info(msg)

    def _save_log_to_file(self):
        path = filedialog.asksaveasfilename(title="로그 저장", defaultextension=".txt", filetypes=[("Text files","*.txt")])
        if not path:
            return
        try:
            txt = self.log_box.get("1.0", tk.END)
            with open(path, "w", encoding="utf-8") as f:
                f.write(txt)
            messagebox.showinfo("완료", f"로그 저장됨: {path}")
        except Exception as e:
            logger.exception("save_log failed")
            messagebox.showerror("오류", f"로그 저장 실패: {e}")

    # ---------------------------
    # Errors & thread checking
    # ---------------------------
    def _on_error(self, msg: str, tb: str):
        # 공통 에러 핸들러: macOS에서는 팝업 대신 로그/상태만 갱신
        self._show_message("ERROR", "오류 발생", msg)

    def _check_thread(self):
        if self._worker_thread and self._worker_thread.is_alive():
            self.root.after(200, self._check_thread)
        else:
            self.progress.stop()
            self._set_run_state(self.RUN_IDLE, "스레드 확인을 완료했습니다.")

    # ---------------------------
    # Settings save / close
    # ---------------------------
    def save_current_settings(self):
        try:
            self.settings["auto_open"] = self.auto_open_var.get()
            self.settings["output_dir"] = self.output_dir_var.get()
            self.settings["include_charts"] = self.include_chart_var.get()
            save_settings(self.settings)
        except Exception:
            logger.exception("save_settings failed")

    def on_closing(self):
        if self._worker_thread and self._worker_thread.is_alive():
            if not messagebox.askokcancel("종료 확인", "작업이 진행중입니다. 종료하시겠습니까?"):
                return
        self.save_current_settings()
        try:
            save_config({
                "last_file": self.input_files[-1] if self.input_files else self.input_file_var.get().strip(),
                "last_output": self.output_dir_var.get().strip() or REPORT_DIR,
                "last_graph_mode": self.graph_mode_var.get(),
                "last_log_level": self.log_level_var.get(),
                "last_columns": self.columns_var.get().strip(),
                "mru_files": self.mru_files,
            })
        except Exception:
            logger.exception("save_config failed on exit")
        self.root.destroy()

    # ---------------------------
    # Help / About
    # ---------------------------
    def _show_about_dialog(self):
        """
        제품 버전 / 용도 / 문의 경로 안내
        """
        info = (
            "ExcelReportGenerator\n"
            f"버전: {__version__}\n\n"
            "엑셀 데이터를 자동으로 분석하고, 그래프와 리포트를 생성해주는 도구입니다.\n"
            "1) 엑셀 파일을 선택하고\n"
            "2) 옵션을 확인한 뒤\n"
            "3) '리포트 생성' 버튼을 눌러 리포트를 확인하세요.\n\n"
            "문제가 발생하면 제공된 가이드 또는 판매 페이지를 통해 문의해 주세요."
        )
        messagebox.showinfo("정보", info)

    # ---------------------------
    # Result helpers
    # ---------------------------
    def _open_report_folder(self):
        """
        리포트 출력 폴더를 파일 탐색기로 연다.
        """
        if REPORT_DIR:
            open_path(REPORT_DIR)

    def _open_graph_folder(self):
        """
        그래프 출력 폴더를 파일 탐색기로 연다.
        """
        if GRAPH_DIR:
            open_path(GRAPH_DIR)

    # ---------------------------
    # Sample files
    # ---------------------------
    def _ensure_sample_files(self):
        """
        RAW_DATA_DIR에 샘플 엑셀 파일이 없으면 간단한 예제 파일 2개 생성.
        - 샘플 매출 데이터
        - 샘플 마케팅 데이터
        """
        try:
            os.makedirs(RAW_DATA_DIR, exist_ok=True)
            existing = [
                f
                for f in os.listdir(RAW_DATA_DIR)
                if f.lower().endswith(".xlsx")
            ]
            if existing:
                return

            import pandas as pd

            sample_sales = pd.DataFrame(
                {
                    "날짜": pd.date_range("2024-01-01", periods=14, freq="D"),
                    "채널": ["온라인", "오프라인"] * 7,
                    "매출": [120000, 80000, 150000, 95000, 130000, 90000, 160000, 110000, 140000, 100000, 170000, 120000, 155000, 105000],
                    "고객수": [45, 30, 52, 34, 48, 32, 58, 38, 50, 35, 60, 40, 53, 36],
                }
            )
            sample_marketing = pd.DataFrame(
                {
                    "캠페인": [f"캠페인{i}" for i in range(1, 9)],
                    "노출수": [10000, 15000, 8000, 20000, 18000, 12000, 22000, 16000],
                    "클릭수": [800, 1200, 500, 1800, 1500, 900, 2000, 1300],
                    "전환수": [40, 60, 20, 90, 80, 45, 100, 70],
                    "광고비": [300000, 450000, 200000, 600000, 550000, 320000, 650000, 480000],
                }
            )

            sample_sales.to_excel(
                os.path.join(RAW_DATA_DIR, "sample_sales.xlsx"), index=False
            )
            sample_marketing.to_excel(
                os.path.join(RAW_DATA_DIR, "sample_marketing.xlsx"), index=False
            )

            logger.info("샘플 엑셀 파일 생성 완료")
        except Exception:
            logger.exception("샘플 엑셀 파일 생성 실패")

    # ---------------------------
    # Utilities
    # ---------------------------
    def _restore_last_state(self):
        # restore last selected file(s) into UI if present
        last = self.config.get("last_file")
        if last and os.path.exists(last):
            self._add_selected_file(last)

# helper
def start_gui():
    root = tk.Tk()
    app = FullReportGUI(root)
    root.mainloop()



if __name__ == "__main__":
    start_gui()
