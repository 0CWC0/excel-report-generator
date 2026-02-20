import json
import os
from excel_report_generator.config.settings import SETTING_PATH

DEFAULT_SETTINGS = {
    "output_dir": "",
    "auto_open": True,
    "include_charts": True,
}


def save_settings(settings: dict):
    """현재 설정을 settings.json에 안전하게 저장."""
    try:
        with open(SETTING_PATH, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=4, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"[ERROR] Failed to save settings: {e}")
        return False


def load_settings():
    """
    settings.json을 불러옴.
    없거나 깨져 있으면 기본값 생성 후 저장.
    기존 설정과 DEFAULT_SETTINGS를 자동 병합.
    """
    # 파일 없으면 생성
    if not os.path.exists(SETTING_PATH):
        save_settings(DEFAULT_SETTINGS)
        return DEFAULT_SETTINGS

    try:
        with open(SETTING_PATH, "r", encoding="utf-8") as f:
            user_settings = json.load(f)

        # 기본값과 병합 (새 옵션 추가 시 하위 호환 유지)
        merged = {**DEFAULT_SETTINGS, **user_settings}

        # 사용자 설정이 미완성(옵션 부족)이면 자동 업데이트 저장
        if merged != user_settings:
            save_settings(merged)

        return merged

    except Exception as e:
        print(f"[WARNING] Settings file corrupted. Resetting: {e}")
        save_settings(DEFAULT_SETTINGS)
        return DEFAULT_SETTINGS
