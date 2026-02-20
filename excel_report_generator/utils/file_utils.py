# utils/file_utils.py
import os, re
import subprocess
import platform
import sys
from datetime import datetime
from pathlib import Path
import pandas as pd


def resource_path(relative_path: str) -> str:
    """
    패키지 내부 리소스(읽기 전용)에 접근할 때 사용.
    - PyInstaller 환경에서는 sys._MEIPASS 를 사용.
    - 개발 환경에서는 패키지 루트를 기준으로 경로 계산.
    relative_path: 예) "data/config/default_settings.json" 또는 "config"
    """
    # PyInstaller 임시 폴더가 존재하면 그걸 우선 사용
    if getattr(sys, "_MEIPASS", None):
        base = sys._MEIPASS
    else:
        # package root (one level up from utils/)
        base = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    return os.path.normpath(os.path.join(base, relative_path))

def get_user_data_dir(app_name: str = "ExcelReportGenerator") -> str:
    """
    사용자 전용 쓰기 가능한 디렉토리 반환 (macOS: ~/Library/Application Support/<app_name>)
    다른 OS 대응도 포함.
    """
    home = Path.home()
    if sys.platform == "darwin":
        p = home / "Library" / "Application Support" / app_name
    elif sys.platform == "win32":
        p = Path(os.getenv("LOCALAPPDATA", home)) / app_name
    else:
        # linux
        p = home / f".{app_name.lower()}"
    p = str(p)
    ensure_dir(p)
    return p

def ensure_dir(path: str):
    """디렉토리 없으면 생성(오류시 표기)"""
    os.makedirs(path, exist_ok=True)

def ensure_graph_dir(base:str,kind:str) -> str:
    root=os.path.join(base, kind)
    os.makedirs(root, exist_ok=True)
    return root

def open_path(path: str):
    if not os.path.exists(path):
        return
    system = platform.system()
    try:
        if system == "Windows":
            os.startfile(path)
        elif system == "Darwin":  # macOS
            subprocess.run(["open", path])
        else:  # Linux
            subprocess.run(["xdg-open", path])
    except Exception as e:
        print(f"[Open Path Error] {e}")

def sanitize_filename_for_fs(name):
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', name)

def _sanitize_basename(name: str) -> str:
    """파일명으로 안전하게 사용할 수 있게 정리 (확장자 제거된 basename 반환)"""
    if not name:
        return datetime.now().strftime("report_%Y%m%d_%H%M%S")
    # 만약 경로가 들어오면 basename만 사용
    base = os.path.basename(name)
    # 확장자 제거
    base = re.sub(r'\.xlsx$|\.xls$|\.csv$', '', base, flags=re.IGNORECASE)
    # 파일 시스템에서 안전하지 않은 문자 제거
    base = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', base)
    base = base.strip().strip('.')
    if not base:
        base = datetime.now().strftime("report_%Y%m%d_%H%M%S")
    return base

def normalize_date_columns(df):
    for col in df.columns:
        col_lower = col.lower()

        # 1️⃣ 컬럼명에 date / time 이 들어간 경우만 1차 후보
        if not any(k in col_lower for k in ("date", "time")):
            continue

        series = df[col]

        # 이미 datetime이면 패스
        if pd.api.types.is_datetime64_any_dtype(series):
            continue

        # 2️⃣ 문자열 → datetime
        if series.dtype == object:
            converted = pd.to_datetime(series, errors="coerce")
            if converted.notna().sum() > 0:
                df[col] = converted
                continue

        # 3️⃣ epoch 숫자 대응
        if pd.api.types.is_numeric_dtype(series):
            converted = pd.to_datetime(series, errors="coerce", unit="ns")
            if converted.notna().sum() > 0:
                df[col] = converted

    return df


