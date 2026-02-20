import os
import sys
from excel_report_generator.utils.file_utils import (
    resource_path,
    get_user_data_dir,
)

APP_NAME = "ExcelReportGenerator"

# ---------- 패키지 내부 리소스 (읽기 전용) ----------
PACKAGE_ROOT = resource_path("")              # 패키지 루트
PACKAGE_DATA_DIR = resource_path("data")
PACKAGE_CONFIG_DIR = resource_path("config")

# ---------- 사용자 쓰기 영역 ----------
USER_DATA_DIR = get_user_data_dir(APP_NAME)

DATA_ROOT = os.path.join(USER_DATA_DIR, "data")
RAW_DATA_DIR = os.path.join(DATA_ROOT, "raw")

OUTPUT_ROOT = os.path.join(DATA_ROOT, "output")
REPORT_DIR = os.path.join(OUTPUT_ROOT, "reports")
GRAPH_DIR = os.path.join(OUTPUT_ROOT, "graphs")

LOG_DIR = os.path.join(USER_DATA_DIR, "logs")
SETTING_PATH = os.path.join(USER_DATA_DIR, "settings.json")

def resource_path(relative_path: str) -> str:
    """
    PyInstaller / 개발환경 공용 리소스 경로
    """
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..")
        )

    return os.path.join(base_path, relative_path)
