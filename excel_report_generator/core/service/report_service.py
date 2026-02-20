# core/service/report_service.py
import os
import sys
import warnings
import matplotlib
matplotlib.use("Agg")  # GUI 백엔드 비활성화 (그래프는 모두 offscreen 렌더링)
import matplotlib.pyplot as plt
import pandas as pd
from typing import Optional, Dict, Any, TypedDict
from excel_report_generator.config.settings import REPORT_DIR, GRAPH_DIR
from excel_report_generator.utils.safe_execute import safe_execute
from excel_report_generator.utils.logger import setup_logger
from excel_report_generator.utils.file_utils import ensure_dir,_sanitize_basename
from excel_report_generator.utils.path import open_path
from excel_report_generator.core.data_loader import load_data
from excel_report_generator.core.graph.graph_generator import generate_graphs
from excel_report_generator.core.models.report_optitons import ReportOptions
from excel_report_generator.core.analysis.analyzer import analyze_dataframe,apply_graph_policy
from excel_report_generator.core.analysis.insight_render import render_insights
from excel_report_generator.core.graph.graph_summary import render_graph_summary_text,summarize_graph_results
from reportlab.platypus import SimpleDocTemplate, Paragraph, Image, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from excel_report_generator.utils.result_utils import (
    init_result,
    make_error,
)
from excel_report_generator.core.errors.error_code import ErrorCode

from openpyxl import Workbook


try:
    import seaborn as sns
    sns.set_style("whitegrid")
except Exception:
    try:
        plt.style.use("ggplot")
    except Exception:
        #스타일 설정 무시하면 패스
        pass

logger = setup_logger(__name__)
plt.style.use("ggplot")  # seaborn 없을 경우 기본 스타일 개선

# ---------- internal helpers ----------
def _safe_to_excel(df: pd.DataFrame, path: str):
    """DataFrame을 엑셀로 안전하게 저장(경로 디렉토리 생성 및 에러 래핑)"""
    ensure_dir(os.path.dirname(path))
    try:
        df.to_excel(path, index=True)
    except Exception as e:
        logger.exception("Failed to save DataFrame to Excel: %s", path)
        raise IOError(f"엑셀 파일 저장에 실패했습니다: {path}. 원인: {e}")

def _valid_datetime_series(s: pd.Series) -> bool:
    """
    시리즈가 날짜/시간 형태인지 판단.
    - datetime dtype이면 True
    - 문자열이면 몇 가지 대표 포맷으로 시도해서 일정 비율 이상이 유효하면 True
    - 포맷이 불명확하면 infer_datetime_format으로 시도(이때 pandas의 UserWarning 억제)
    """
    # 1) 이미 datetime dtype이면 True
    if pd.api.types.is_datetime64_any_dtype(s):
        return True

    # 2) 비어있거나 모두 결측이면 False
    non_na = s.dropna()
    if non_na.empty:
        return False

    # 3) 샘플 확보 (최대 200개 샘플)
    sample = non_na.astype(str).iloc[:200].tolist()

    # 4) 시도할 포맷 목록 (자주 쓰이는 것들)
    trial_formats = [
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%Y.%m.%d",
        "%Y%m%d",
        "%d-%m-%Y",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%Y-%m-%d %H:%M:%S",
        "%Y/%m/%d %H:%M:%S",
    ]

    def try_format(fmt):
        # 주어진 포맷으로 파싱 시도 (성능 위해 sample에 대해 시도)
        parsed = pd.to_datetime(pd.Series(sample), format=fmt, errors="coerce")
        valid = parsed.notna().sum()
        return valid, len(parsed)

    # 5) 포맷별로 시도해서 유효 비율 체크 (최소 30% 이상이면 datetime으로 판단)
    for fmt in trial_formats:
        valid, total = try_format(fmt)
        if total > 0 and (valid / total) >= 0.3:
            return True

    # 6) 포맷 명시로 못잡으면 infer_datetime_format으로 전체 시도 (경고 억제)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", category=UserWarning)
            converted = pd.to_datetime(non_na.astype(str), errors="coerce")
        valid = converted.notna().sum()
        total = len(non_na)
        # 최소 유효 비율을 조금 더 관대하게 설정 (10% 이상이면 True)
        return total > 0 and (valid / total) >= 0.3
    except Exception:
        return False

#요약 보고서 타입
class SummaryResult(TypedDict):
    basic_stats: Dict[str, Dict[str, Dict[str, float]]]
    missing_ratio: Dict[str, float]
    outliers: Dict[str, int]
    top_values: Dict[str, Dict[Any, int]]

# ---------- public API ----------
def generate_summary(df: pd.DataFrame) -> SummaryResult:
    summary: SummaryResult = {
        "basic_stats": {},
        "missing_ratio": {},
        "outliers": {},
        "top_values": {},
    }

    numeric_df = df.select_dtypes(include=["number"])
    categorical_df = df.select_dtypes(include=["object", "category", "bool"])
    datetime_df = df.select_dtypes(include=["datetime64"])

    # 1) basic stats
    if not numeric_df.empty:
        summary["basic_stats"]["numeric"] = numeric_df.describe().to_dict()

    if not categorical_df.empty:
        summary["basic_stats"]["categorical"] = categorical_df.describe().to_dict()

    if not datetime_df.empty:
        summary["basic_stats"]["datetime"] = datetime_df.describe().to_dict()

    # 2) missing ratio
    summary["missing_ratio"] = (df.isna().mean() * 100).round(2).to_dict()

    # 3) outliers
    for col in numeric_df.columns:
        series = numeric_df[col].dropna()
        if series.empty:
            summary["outliers"][col] = 0
            continue

        Q1, Q3 = series.quantile([0.25, 0.75])
        IQR = Q3 - Q1
        lower, upper = Q1 - 1.5 * IQR, Q3 + 1.5 * IQR
        summary["outliers"][col] = int(
            ((series < lower) | (series > upper)).sum()
        )

    # 4) top values
    for col in categorical_df.columns:
        summary["top_values"][col] = (
            categorical_df[col].value_counts().head(3).to_dict()
        )

    return summary

def save_summary(
    summary: SummaryResult,
    file_name: str,
    output_dir: Optional[str] = None,
) -> str:
    """
    SummaryResult를 Excel 파일로 저장한다.
    - basic_stats: numeric / categorical / datetime → 개별 시트
    - missing_ratio → 시트
    - outliers → 시트
    - top_values → 시트
    """

    base = _sanitize_basename(file_name)
    out_dir = output_dir or REPORT_DIR

    summary_dir=os.path.join(out_dir,file_name)

    ensure_dir(summary_dir)

    output_path = os.path.join(
        summary_dir,
        f"{base}_summary.xlsx"
    )
    try:
        with pd.ExcelWriter(output_path, engine="openpyxl") as writer:

            # 1️⃣ basic stats
            basic_stats = summary.get("basic_stats", {})
            for stat_type, stat_data in basic_stats.items():
                if not stat_data:
                    continue

                df = pd.DataFrame(stat_data)
                df.to_excel(
                    writer,
                    sheet_name=f"{stat_type}_stats"
                )

            # 2️⃣ missing ratio
            missing_ratio = summary.get("missing_ratio", {})
            if missing_ratio:
                (
                    pd.Series(missing_ratio, name="missing_ratio(%)")
                    .to_frame()
                    .to_excel(writer, sheet_name="missing_ratio")
                )

            # 3️⃣ outliers
            outliers = summary.get("outliers", {})
            if outliers:
                (
                    pd.Series(outliers, name="outlier_count")
                    .to_frame()
                    .to_excel(writer, sheet_name="outliers")
                )

            # 4️⃣ top values
            top_values = summary.get("top_values", {})
            if top_values:
                rows = []
                for col, values in top_values.items():
                    for value, count in values.items():
                        rows.append({
                            "column": col,
                            "value": value,
                            "count": count,
                        })

                if rows:
                    pd.DataFrame(rows).to_excel(
                        writer,
                        sheet_name="top_values",
                        index=False
                    )

        logger.info("Summary saved: %s", output_path)
        return output_path

    except Exception as e:
        logger.exception("Failed to save summary")
        raise IOError(f"요약 파일 저장 실패: {e}")

from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

#===============================
#overview design area
#===============================
def _style_cell(ws, cell, *, bold=False, size=11, bg=None, align="left"):
    ws[cell].font = Font(bold=bold, size=size)
    ws[cell].alignment = Alignment(
        horizontal="center" if align == "center" else "left",
        vertical="center"
    )
    if bg:
        ws[cell].fill = PatternFill(
            start_color=bg,
            end_color=bg,
            fill_type="solid"
        )

def extract_key_insights(result, max_items=3, max_len=120):
    """
    Overview에 표시할 대표 인사이트 추출
    """
    insights = result.get("insights", {})
    graph_links = result.get("linked", [])

    linked_set = set()
    for item in graph_links:
        linked_set.add(item["insight"])

    selected = []

    # 1️⃣ 그래프와 연결된 인사이트 우선
    for section, lines in insights.items():
        for line in lines:
            if line in linked_set and line not in selected:
                selected.append(line)
                if len(selected) >= max_items:
                    return _trim_insights(selected, max_len)

    # 2️⃣ 나머지 인사이트 채우기
    for section, lines in insights.items():
        for line in lines:
            if line not in selected:
                selected.append(line)
                if len(selected) >= max_items:
                    return _trim_insights(selected, max_len)

    return _trim_insights(selected, max_len)


def _trim_insights(lines, max_len):
    trimmed = []
    for line in lines:
        if len(line) > max_len:
            line = line[:max_len - 3] + "..."
        trimmed.append(line)
    return trimmed

def build_overview_sheet(ws, result, df, file_name, options):
    ws.title = "Overview"

    # ===== 공통 스타일 (세련된 색상 팔레트) =====
    header_bg = "4A90E2"  # 모던한 블루
    header_fg = "FFFFFF"  # 흰색 텍스트
    section_bg = "E3F2FD"  # 매우 연한 블루
    key_bg = "BBDEFB"  # 연한 블루
    accent_bg = "F5F5F5"  # 연한 회색
    success_bg = "E8F5E9"  # 연한 그린
    warning_bg = "FFF3E0"  # 연한 오렌지
    info_bg = "E1F5FE"  # 연한 시안
    
    # 테두리 스타일
    thin = Side(style="thin", color="B4C6E7")
    medium = Side(style="medium", color="4472C4")
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    header_border = Border(left=medium, right=medium, top=medium, bottom=medium)

    # ===== 타이틀 (세련된 스타일) =====
    ws.merge_cells(start_row=1, start_column=1, end_row=2, end_column=6)
    title_cell = ws.cell(row=1, column=1)
    title_cell.value = "📊 Excel 자동 분석 리포트"
    title_cell.font = Font(size=22, bold=True, color=header_fg)
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    title_cell.fill = PatternFill(start_color=header_bg, end_color=header_bg, fill_type="solid")
    title_cell.border = header_border
    ws.row_dimensions[1].height = 35
    ws.row_dimensions[2].height = 35

    ws.merge_cells(start_row=3, start_column=1, end_row=3, end_column=6)
    subtitle_cell = ws.cell(row=3, column=1)
    subtitle_cell.value = f"📁 파일명: {file_name}  |  📅 생성일: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}"
    subtitle_cell.font = Font(size=11, color="555555", italic=True)
    subtitle_cell.alignment = Alignment(horizontal="center", vertical="center")
    subtitle_cell.fill = PatternFill(start_color=accent_bg, end_color=accent_bg, fill_type="solid")
    ws.row_dimensions[3].height = 22

    # ===== 요약 카드 (개선된 스타일) =====
    ws["A5"] = "데이터 요약"
    summary_header = ws["A5"]
    summary_header.font = Font(size=12, bold=True, color=header_fg)
    summary_header.fill = PatternFill(start_color=header_bg, end_color=header_bg, fill_type="solid")
    summary_header.alignment = Alignment(horizontal="left", vertical="center")
    summary_header.border = header_border
    ws.row_dimensions[5].height = 25

    summary_items = [
        ("행 개수", len(df)),
        ("열 개수", len(df.columns)),
        ("인사이트", sum(len(v) for v in result.get("insights", {}).values())),
        ("그래프", len(result.get("graphs", {}).get("files", []))),
    ]

    # 카드별 색상 매핑
    card_colors = [section_bg, key_bg, success_bg, info_bg]
    
    col = 1
    for idx, (title, value) in enumerate(summary_items):
        ws.merge_cells(start_row=6, start_column=col, end_row=6, end_column=col + 1)
        ws.merge_cells(start_row=7, start_column=col, end_row=8, end_column=col + 1)

        cell_title = ws.cell(row=6, column=col)
        cell_value = ws.cell(row=7, column=col)

        # 이모티콘 추가
        icons = ["📊", "📋", "💡", "📈"]
        cell_title.value = f"{icons[idx]} {title}"
        cell_value.value = f"{value:,}" if isinstance(value, int) else value

        # 카드별 다른 색상
        card_bg = card_colors[idx % len(card_colors)]
        cell_title.fill = PatternFill(start_color=card_bg, end_color=card_bg, fill_type="solid")
        cell_value.fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

        cell_title.font = Font(size=11, bold=True, color="2C3E50")
        cell_value.font = Font(size=20, bold=True, color=header_bg)

        cell_title.alignment = Alignment(horizontal="center", vertical="center")
        cell_value.alignment = Alignment(horizontal="center", vertical="center")
        
        # 행 높이 조정
        ws.row_dimensions[6].height = 25
        ws.row_dimensions[7].height = 35
        ws.row_dimensions[8].height = 35

        # 테두리 스타일 개선
        for r in range(6, 9):
            for c in range(col, col + 2):
                cell = ws.cell(row=r, column=c)
                cell.border = box
                if r == 7:  # 값 셀에 그림자 효과
                    cell.border = Border(
                        left=Side(style="thin", color="CCCCCC"),
                        right=Side(style="thin", color="CCCCCC"),
                        top=Side(style="medium", color=header_bg),
                        bottom=Side(style="thin", color="CCCCCC")
                    )

        col += 2

    # ===== 분석 옵션 (개선된 스타일) =====
    ws["A10"] = "⚙️ 분석 설정"
    settings_header = ws["A10"]
    settings_header.font = Font(size=12, bold=True, color=header_fg)
    settings_header.fill = PatternFill(start_color=header_bg, end_color=header_bg, fill_type="solid")
    settings_header.alignment = Alignment(horizontal="left", vertical="center")
    settings_header.border = header_border
    ws.row_dimensions[10].height = 25

    settings = [
        ("분석 깊이", options.analysis.depth),
        ("그래프 모드", options.graph.mode),
        ("인사이트 레벨", options.insight.detail_level),
    ]
    
    # 설정 항목 표시
    row = 11
    for key, value in settings:
        ws[f"A{row}"] = f"  • {key}: {value}"
        cell = ws[f"A{row}"]
        cell.font = Font(size=10, color="2C3E50")
        cell.alignment = Alignment(horizontal="left", vertical="center")
        cell.fill = PatternFill(start_color=accent_bg, end_color=accent_bg, fill_type="solid")
        cell.border = box
        ws.row_dimensions[row].height = 20
        row += 1

    # ===== 대표 인사이트 (개선된 스타일) =====
    key_insights = extract_key_insights(result)

    ws["A14"] = "💡 핵심 인사이트"
    insight_header = ws["A14"]
    insight_header.font = Font(size=13, bold=True, color=header_fg)
    insight_header.fill = PatternFill(start_color=header_bg, end_color=header_bg, fill_type="solid")
    insight_header.alignment = Alignment(horizontal="left", vertical="center")
    insight_header.border = header_border
    ws.row_dimensions[14].height = 28

    row = 15
    for i, insight in enumerate(key_insights, start=1):
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
        cell = ws[f"A{row}"]
        cell.value = f"{i}. {insight}"
        cell.font = Font(size=11, color="2C3E50")
        cell.alignment = Alignment(vertical="center", horizontal="left", wrap_text=True)
        cell.border = box
        # 줄무늬 효과
        if i % 2 == 0:
            cell.fill = PatternFill(start_color=accent_bg, end_color=accent_bg, fill_type="solid")
        else:
            cell.fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
        ws.row_dimensions[row].height = 25
        row += 1

    # ===== 신뢰 메시지 =====
    ws.merge_cells("D10:F13")
    ws["D10"] = (
        "이 리포트는 업로드된 데이터를 기반으로\n"
        "자동 분석된 결과입니다.\n\n"
        "✔ 재현 가능\n"
        "✔ 옵션 기반 분석\n"
        "✔ 데이터 변경 시 재생성 가능"
    )
    ws["D10"].alignment = Alignment(vertical="top")
    ws["D10"].fill = PatternFill(start_color="F9FAFB", end_color="F9FAFB", fill_type="solid")
    ws["D10"].border = box

    # ===== 컬럼 폭 =====
    ws.column_dimensions["A"].width = 20
    ws.column_dimensions["B"].width = 20
    ws.column_dimensions["C"].width = 6
    ws.column_dimensions["D"].width = 25
    ws.column_dimensions["E"].width = 25
    ws.column_dimensions["F"].width = 25

def generate_action_sentence(insight: str, depth: str = "basic") -> str:
    """
    인사이트 문장을 기반으로 분석 레벨(depth)에 맞는 '권장 액션' 생성
    """

    text = insight.lower()

    # =========================
    # fast: 액션 최소화
    # =========================
    if depth == "fast":
        return "해당 결과는 참고용으로 간단히 확인할 수 있습니다."

    # =========================
    # 증가 / 상승
    # =========================
    if "증가" in text or "상승" in text:
        if depth == "basic":
            return (
                "지표가 상승한 구간의 시점이나 조건을 중심으로 "
                "추가적인 변화 요인이 있는지 확인해볼 수 있습니다."
            )
        if depth == "deep":
            return (
                "상승 패턴이 반복적으로 나타나는지 확인하고, "
                "외부 요인(시즌성, 정책, 이벤트 등)의 영향 여부를 "
                "의사결정 관점에서 검토해볼 수 있습니다."
            )

    # =========================
    # 감소 / 하락
    # =========================
    if "감소" in text or "하락" in text:
        if depth == "basic":
            return (
                "감소 추세가 일시적인 현상인지, "
                "지속적인 변화인지 점검해볼 수 있습니다."
            )
        if depth == "deep":
            return (
                "감소 원인이 구조적인 변화인지 외부 요인인지 구분하고, "
                "향후 리스크 요인으로 작용할 가능성을 평가해볼 수 있습니다."
            )

    # =========================
    # 변동성 / 분산 / 편차
    # =========================
    if "편차" in text or "분산" in text or "변동성" in text:
        if depth == "basic":
            return (
                "값의 변동이 큰 구간을 중심으로 "
                "특정 조건이나 이벤트가 있었는지 확인해볼 수 있습니다."
            )
        if depth == "deep":
            return (
                "변동성이 집중된 구간을 분리 분석하여 "
                "이상치 또는 구조적 패턴 여부를 검증해볼 수 있습니다."
            )

    # =========================
    # 상관관계
    # =========================
    if "상관" in text or "correlation" in text:
        if depth == "basic":
            return (
                "관련 지표 간의 관계가 일관되게 유지되는지 "
                "다른 구간에서도 확인해볼 수 있습니다."
            )
        if depth == "deep":
            return (
                "상관관계가 실제 업무 맥락에서 인과적 의미를 가지는지 "
                "추가 지표나 세분화된 분석을 통해 검증해볼 수 있습니다."
            )

    # =========================
    # 평균 vs 중앙값
    # =========================
    if "평균" in text and "중앙값" in text:
        if depth == "basic":
            return (
                "분포가 한쪽으로 치우쳐 있는지 "
                "간단히 확인해볼 수 있습니다."
            )
        if depth == "deep":
            return (
                "극단값이 결과에 미치는 영향을 분리 분석하여 "
                "의사결정에 미치는 영향을 점검해볼 수 있습니다."
            )

    # =========================
    # fallback
    # =========================
    if depth == "deep":
        return (
            "해당 결과를 기반으로 추가적인 가설을 설정하고, "
            "의사결정 전 보조 분석 자료로 활용할 수 있습니다."
        )

    return "해당 결과를 기준으로 추가 분석이 필요한 영역을 선별해볼 수 있습니다."

def build_insight_action_pairs(result, depth: str,max_items=3):
    """
    [
      {
        "insight": "...",
        "action": "..."
      }
    ]
    """
    pairs = []

    key_insights = extract_key_insights(result, max_items=max_items)

    for insight in key_insights:
        pairs.append({
            "insight": insight,
            "action": generate_action_sentence(insight,depth),
        })

    return pairs

def write_summary_excel(
    *,
    result: dict,
    df,
    file_name: str,
    options
):
    """
    최종 판매용 Excel 리포트 생성
    """

    wb = Workbook()

    ws_overview = wb.active
    ws_overview.title = "Overview"

    build_overview_sheet(
        ws_overview,
        result,
        df,
        file_name,
        options
    )

    add_insight_graph_block(
        ws=ws_overview,
        result=result,
        start_row=15,
    )

    add_insight_action_block(
        ws_overview,
        result,
        options.analysis.depth,
        22
    )

    # ======================================================
    # 1⃣ Insights (개선된 스타일)
    # ======================================================
    ws = wb.create_sheet("Insights")
    
    # 헤더
    ws["A1"] = "💡 인사이트"
    header_cell = ws["A1"]
    header_cell.font = Font(size=14, bold=True, color=header_fg)
    header_cell.fill = PatternFill(start_color=header_bg, end_color=header_bg, fill_type="solid")
    header_cell.alignment = Alignment(horizontal="left", vertical="center")
    header_cell.border = header_border
    ws.row_dimensions[1].height = 30
    
    row = 2
    section_idx = 0
    section_colors = [section_bg, key_bg, success_bg, info_bg]
    
    for section, lines in result.get("insights", {}).items():
        # 섹션 헤더
        ws[f"A{row}"] = f"▶ {section}"
        section_cell = ws[f"A{row}"]
        section_cell.font = Font(size=12, bold=True, color="2C3E50")
        section_cell.fill = PatternFill(
            start_color=section_colors[section_idx % len(section_colors)],
            end_color=section_colors[section_idx % len(section_colors)],
            fill_type="solid"
        )
        section_cell.alignment = Alignment(horizontal="left", vertical="center")
        section_cell.border = box
        ws.row_dimensions[row].height = 25
        row += 1

        # 인사이트 항목
        for line_idx, line in enumerate(lines):
            ws[f"A{row}"] = f"  • {line}"
            insight_cell = ws[f"A{row}"]
            insight_cell.font = Font(size=11, color="2C3E50")
            insight_cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            insight_cell.border = box
            # 줄무늬 효과
            if line_idx % 2 == 0:
                insight_cell.fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
            else:
                insight_cell.fill = PatternFill(start_color=accent_bg, end_color=accent_bg, fill_type="solid")
            ws.row_dimensions[row].height = 22
            row += 1

        row += 1  # 섹션 간 간격
        section_idx += 1

    ws.column_dimensions["A"].width = 120

    # ======================================================
    # 2⃣ Graph Summary (개선된 스타일)
    # ======================================================
    ws = wb.create_sheet("Graph Summary")

    ws["A1"] = "📈 그래프 요약"
    header_cell = ws["A1"]
    header_cell.font = Font(size=14, bold=True, color=header_fg)
    header_cell.fill = PatternFill(start_color=header_bg, end_color=header_bg, fill_type="solid")
    header_cell.alignment = Alignment(horizontal="left", vertical="center")
    header_cell.border = header_border
    ws.row_dimensions[1].height = 30

    graph_summary = result.get("graph_summary", {})
    
    graph_type_icons = {
        "histogram": "📊",
        "heatmap": "🔥",
        "scatter": "📉",
    }

    row = 3
    type_idx = 0
    type_colors = [section_bg, key_bg, success_bg]
    
    for graph_type, items in graph_summary.items():
        icon = graph_type_icons.get(graph_type.lower(), "📈")
        ws[f"A{row}"] = f"{icon} {graph_type}"
        type_cell = ws[f"A{row}"]
        type_cell.font = Font(size=12, bold=True, color="2C3E50")
        type_cell.fill = PatternFill(
            start_color=type_colors[type_idx % len(type_colors)],
            end_color=type_colors[type_idx % len(type_colors)],
            fill_type="solid"
        )
        type_cell.alignment = Alignment(horizontal="left", vertical="center")
        type_cell.border = box
        ws.row_dimensions[row].height = 25
        row += 1

        for item_idx, item in enumerate(items):
            ws[f"A{row}"] = f"  • {item}"
            item_cell = ws[f"A{row}"]
            item_cell.font = Font(size=11, color="2C3E50")
            item_cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            item_cell.border = box
            # 줄무늬 효과
            if item_idx % 2 == 0:
                item_cell.fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
            else:
                item_cell.fill = PatternFill(start_color=accent_bg, end_color=accent_bg, fill_type="solid")
            ws.row_dimensions[row].height = 22
            row += 1

        row += 1
        type_idx += 1

    ws.column_dimensions["A"].width = 100

    # ======================================================
    # 3⃣ Raw Summary (개선된 스타일)
    # ======================================================
    ws = wb.create_sheet("Data Summary")

    summary = generate_summary(df)

    # 헤더 작성 (개선된 스타일)
    header_row = ["📋 컬럼", "⚠️ 결측치(%)", "🔍 이상치", "📊 주요 값"]
    ws.append(header_row)
    
    # 헤더 스타일 적용
    for col_idx, header in enumerate(header_row, start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.font = Font(size=12, bold=True, color=header_fg)
        cell.fill = PatternFill(start_color=header_bg, end_color=header_bg, fill_type="solid")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = header_border
    ws.row_dimensions[1].height = 28

    # 각 컬럼별 요약 정보 작성
    for row_idx, col in enumerate(df.columns, start=2):
        missing_ratio = summary["missing_ratio"].get(col, 0.0)
        outliers = summary["outliers"].get(col, 0)
        
        # top_values 처리
        top_vals = summary["top_values"].get(col, {})
        top_vals_str = ", ".join([f"{k}({v})" for k, v in list(top_vals.items())[:3]]) if top_vals else ""
        
        ws.append([
            col,
            missing_ratio,
            outliers,
            top_vals_str,
        ])
        
        # 행 스타일 적용 (줄무늬 효과 및 조건부 색상)
        for col_idx in range(1, 5):
            cell = ws.cell(row=row_idx, column=col_idx)
            
            # 배경색 (줄무늬)
            if row_idx % 2 == 0:
                cell.fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
            else:
                cell.fill = PatternFill(start_color=accent_bg, end_color=accent_bg, fill_type="solid")
            
            # 결측치가 많으면 경고 색상
            if col_idx == 2 and missing_ratio > 20:
                cell.fill = PatternFill(start_color=warning_bg, end_color=warning_bg, fill_type="solid")
            
            # 이상치가 많으면 정보 색상
            if col_idx == 3 and outliers > 10:
                cell.fill = PatternFill(start_color=info_bg, end_color=info_bg, fill_type="solid")
            
            cell.border = box
            cell.alignment = Alignment(
                horizontal="left" if col_idx == 1 or col_idx == 4 else "center",
                vertical="center"
            )
            
            # 폰트 스타일
            if col_idx == 1:  # 컬럼명
                cell.font = Font(size=11, bold=True, color="2C3E50")
            else:
                cell.font = Font(size=10, color="2C3E50")
        
        # 숫자 포맷 적용
        ws.cell(row=row_idx, column=2).number_format = "0.00"  # missing_ratio
        ws.cell(row=row_idx, column=3).number_format = "0"  # outliers
        
        ws.row_dimensions[row_idx].height = 22

    # 컬럼 너비 조정
    ws.column_dimensions["A"].width = 28  # 컬럼명
    ws.column_dimensions["B"].width = 16  # missing_ratio
    ws.column_dimensions["C"].width = 14  # outliers
    ws.column_dimensions["D"].width = 45  # top_values

    # ======================================================
    # 5️⃣ 저장
    # ======================================================
    output_dir = options.report_dir or os.getcwd()
    os.makedirs(output_dir, exist_ok=True)

    output_path = os.path.join(
        output_dir,
        f"{os.path.splitext(file_name)[0]}_final_report.xlsx"
    )

    wb.save(output_path)

    # result에 최종 경로 갱신
    result["final_report_path"] = output_path

def pair_insight_with_graphs(result, max_items=3):
    """
    [(insight, graph_path), ...]
    """
    pairs = []

    for item in result.get("linked", []):
        insight = item["insight"]
        graphs = item.get("graphs", [])
        if graphs:
            pairs.append((insight, graphs[0]))

        if len(pairs) >= max_items:
            break

    return pairs

from openpyxl.drawing.image import Image as XLImage

def add_insight_action_block(ws, result, depth,start_row):
    pairs = build_insight_action_pairs(result,depth)

    THIN_BORDER = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    row = start_row
    for idx, item in enumerate(pairs, start=1):
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
        cell = ws.cell(row=row, column=1)
        cell.value = f"▶ 권장 액션: {item['action']}"
        cell.alignment = Alignment(wrap_text=True)
        cell.font = Font(italic=True)
        cell.border = THIN_BORDER
        row += 1

def add_insight_graph_block(ws, result, start_row=15):
    pairs = pair_insight_with_graphs(result)

    row = start_row
    from openpyxl.styles import Border, Side

    THIN_BORDER = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )
    for idx, (insight, graph_path) in enumerate(pairs, start=1):
        # 인사이트 텍스트
        ws.merge_cells(start_row=row, start_column=1, end_row=row+3, end_column=3)
        text_cell = ws.cell(row=row, column=1)
        text_cell.value = f"{idx}. {insight}"
        text_cell.alignment = Alignment(vertical="top", wrap_text=True)
        text_cell.border = THIN_BORDER

        # 그래프 이미지
        if os.path.exists(graph_path):
            img = XLImage(graph_path)
            img.width = 240
            img.height = 160
            ws.add_image(img, f"D{row}")

        row += 4

def export_overview_pdf(result, file_name, output_dir):
    pdf_path = os.path.join(
        output_dir,
        f"{os.path.splitext(file_name)[0]}_overview.pdf"
    )

    doc = SimpleDocTemplate(pdf_path, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("<b>Excel 자동 분석 리포트</b>", styles["Title"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph(f"파일명: {file_name}", styles["Normal"]))
    story.append(Spacer(1, 12))

    # 핵심 인사이트
    pairs = pair_insight_with_graphs(result)

    for insight, graph_path in pairs:
        story.append(Paragraph(f"• {insight}", styles["Normal"]))
        story.append(Spacer(1, 6))

        if os.path.exists(graph_path):
            img = Image(graph_path, width=400, height=250)
            story.append(img)
            story.append(Spacer(1, 12))

    doc.build(story)
    return pdf_path

def _resolve_corr_threshold(depth: str) -> float:
    return {
        "fast": 0.9,
        "basic": 0.6,
        "deep": 0.4,
    }.get(depth, 0.6)

def _handle_open_target(target: str, result: dict):
    """
    리포트 생성 후 결과 파일 자동 열기.
    - macOS에서는 Finder/Tk와의 충돌을 피하기 위해 자동 열기를 비활성화하고,
      GUI 쪽에서 제공하는 '리포트/그래프 폴더 열기' 버튼을 사용하도록 유도한다.
    """
    try:
        # macOS에서는 자동으로 Finder를 여는 과정에서 Tk와 Cocoa가 충돌하며
        # 'autorelease pool ... corrupted'가 발생할 수 있어, 자동 열기를 막는다.
        if sys.platform == "darwin":
            logger.info("macOS: 자동 결과 열기(open_target)를 건너뜁니다. GUI 버튼을 사용하세요.")
            return

        if target == "summary" and result.get("summary_path"):
            open_path(result["summary_path"])

        elif target == "all":
            if result.get("summary_path"):
                open_path(result["summary_path"])
            for f in result.get("graphs", {}).get("files", []):
                open_path(f)
    except Exception:
        logger.warning("open_target failed")

#연결 매핑 함수

def map_insights_to_graphs(
    insights: dict,
    graph_files: list[str],
) -> list[dict]:

    mapped = []

    if not insights or not graph_files:
        return mapped

    # 그래프 메타 사전 구축
    graph_meta = []
    for f in graph_files:
        name = os.path.basename(f).lower()

        meta = {
            "path": f,
            "type": None,
            "columns": []
        }

        if "hist" in name:
            meta["type"] = "distribution"
            meta["columns"] = [name.replace("_hist.png", "")]
        elif "_vs_" in name:
            meta["type"] = "correlation"
            cols = name.split("_vs_")
            meta["columns"] = [
                cols[0],
                cols[1].replace("_scatter.png", "")
            ]
        elif "heatmap" in name:
            meta["type"] = "correlation"

        graph_meta.append(meta)

    # 인사이트 → 그래프 매핑
    for category, texts in insights.items():
        for text in texts:
            related = []

            for g in graph_meta:
                if g["type"] != category:
                    continue

                # 컬럼명이 인사이트 문장에 포함되면 연결
                if any(col in text.lower() for col in g["columns"]):
                    related.append(g["path"])

            mapped.append({
                "category": category,
                "insight": text,
                "graphs": related
            })

    return mapped


#보고서 만들기 함수
# =========================================================
# Full report (UPDATED)
# =========================================================

@safe_execute
def run_full_report(file_name: str, options: ReportOptions) -> dict:
    logger.info("START run_full_report")

    # ---------- 0. result 초기화 ----------
    result = init_result(file_name)

    # ---------- 1. 데이터 로드 ----------
    try:
        df = load_data(file_name)
        if df is None or df.empty:
            result["errors"].append(
                make_error(
                    ErrorCode.EMPTY_DATAFRAME,
                    "데이터가 비어 있습니다.",
                    "내용이 있는 시트를 선택하세요."
                )
            )
            return result
    except Exception as e:
        result["errors"].append(
            make_error(
                ErrorCode.FILE_LOAD_FAILED,
                "파일을 읽을 수 없습니다.",
                str(e)
            )
        )
        return result

    # ---------- 2. 컬럼 필터 ----------
    if options.analysis.columns:
        try:
            df = df[options.analysis.columns]
        except Exception as e:
            result["warnings"].append(f"컬럼 필터 적용 실패: {e}")

    # ---------- 3. 요약 ----------
    try:
        summary = generate_summary(df)
        result["summary_path"] = save_summary(
            summary,
            file_name,
            output_dir=options.report_dir,
        )
    except Exception as e:
        result["warnings"].append(f"요약 생성 실패: {e}")

    # ---------- 4. 분석 ----------
    try:
        if df.select_dtypes(include="number").empty:
            result["errors"].append(
                make_error(
                    ErrorCode.NO_NUMERIC_COLUMNS,
                    "숫자 컬럼이 없습니다.",
                    "숫자 데이터가 포함된 열을 선택하세요."
                )
            )
            return result

        corr_threshold = _resolve_corr_threshold(options.analysis.depth)
        analysis = analyze_dataframe(df, correlation_threshold=corr_threshold)

        result["analysis"] = analysis
        result["analysis_completed"] = True
        result["warnings"].extend(getattr(analysis, "warnings", []))

        apply_graph_policy(analysis)

    except Exception as e:
        result["errors"].append(
            make_error(
                ErrorCode.ANALYSIS_FAILED,
                "데이터 분석 중 오류가 발생했습니다.",
                str(e)
            )
        )
        return result

    # ---------- 5. 인사이트 ----------
    if options.insight.enabled:
        try:
            result["insights"] = render_insights(
                analysis,
                depth=options.insight.detail_level,
            )
        except Exception as e:
            result["warnings"].append(f"인사이트 생성 실패: {e}")

    result["insight_actions"] = build_insight_action_pairs(
        result=result,
        depth=options.analysis.depth,
        max_items=3,
    )

    # ---------- 6. 그래프 ----------
    if options.graph.mode != "none":
        try:
            graph_output_dir = os.path.join(
                options.graph_dir or GRAPH_DIR,
                os.path.splitext(file_name)[0],
            )

            result["graphs"] = generate_graphs(
                df=df,
                analysis=analysis,
                file_name=file_name,
                out_dir=graph_output_dir,
                mode=options.graph.mode,
                analysis_depth=options.analysis.depth,
                numeric_options=options.graph.numeric,
                strategy_options=options.graph.strategy,
                layout_options=options.graph.layout,
            )

            if not result["graphs"].get("success"):
                result["warnings"].append("그래프 생성에 실패했습니다.")

        except Exception as e:
            result["warnings"].append(f"그래프 생성 중 오류: {e}")

    # ---------- 7. 그래프 요약 ----------
    graph_files = result["graphs"].get("files", [])
    if graph_files:
        try:
            result["graph_summary"] = summarize_graph_results(graph_files)
            result["graph_summary_text"] = render_graph_summary_text(
                result["graph_summary"]
            )
        except Exception as e:
            result["warnings"].append(f"그래프 요약 실패: {e}")

    # ---------- 8. 인사이트-그래프 연결 ----------
    if result["insights"] and graph_files:
        try:
            result["linked"] = map_insights_to_graphs(
                insights=result["insights"],
                graph_files=graph_files,
            )
        except Exception as e:
            result["warnings"].append(f"인사이트-그래프 연결 실패: {e}")

    # ---------- 9. 리포트 출력 ----------
    try:
        write_summary_excel(
            result=result,
            df=df,
            file_name=file_name,
            options=options,
        )
    except Exception as e:
        result["warnings"].append(f"엑셀 리포트 생성 실패: {e}")

    try:
        result["overview_pdf_path"] = export_overview_pdf(
            result=result,
            file_name=file_name,
            output_dir=options.report_dir,
        )
    except Exception as e:
        result["warnings"].append(f"PDF 생성 실패: {e}")

    # ---------- 10. 성공 판정 ----------
    result["success"] = result["analysis_completed"]

    # ---------- 11. 후처리 ----------
    try:
        _handle_open_target(options.open_target, result)
    except Exception as e:
        result["warnings"].append(f"결과 열기 실패: {e}")

    logger.info("END run_full_report")
    return result




# =========================================================
# Result message (UNCHANGED)
# =========================================================

def format_result_message(result: dict) -> str:
    # 실패
    if result.get("error"):
        return (
            "보고서 생성에 실패했습니다.\n"
            f"원인: {result.get('error')}"
        )

    success = result.get("success", False)
    summary_ok = bool(result.get("summary_path"))
    graph_files = result.get("graphs", {}).get("files", [])
    graph_count = len(graph_files)

    lines = []

    # 전체 상태
    if success:
        lines.append("보고서 생성이 완료되었습니다.")
    else:
        lines.append("일부 항목만 생성되었습니다.")

    # 결과 요약
    lines.append("")
    lines.append("생성 결과 요약")

    if summary_ok:
        lines.append("- 요약 보고서 생성됨")
    else:
        lines.append("- 요약 보고서 생성 실패")

    if graph_count > 0:
        lines.append(f"- 그래프 {graph_count}개 생성됨")
    else:
        lines.append("- 그래프 생성되지 않음")

    # 다음 단계 안내
    lines.append("")
    if success:
        lines.append("분석 결과는 상단 탭에서 확인할 수 있습니다.")
    else:
        lines.append("자세한 내용은 로그 탭을 확인해 주세요.")

    return "\n".join(lines)




