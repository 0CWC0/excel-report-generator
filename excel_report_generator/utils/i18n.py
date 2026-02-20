# excel_report_generator/utils/i18n.py
"""
다국어 지원 모듈 (i18n)
언어 파일을 로드하고 번역 문자열을 제공합니다.
"""
import json
import os
from typing import Dict, Optional
from excel_report_generator.config.setting_manager import load_settings, save_settings

# 지원 언어 목록
SUPPORTED_LANGUAGES = {
    "ko": "한국어",
    "en": "English"
}

# 기본 언어
DEFAULT_LANGUAGE = "ko"

# 번역 파일 경로
TRANSLATIONS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "translations")

# 전역 번역 딕셔너리
_translations: Dict[str, Dict[str, str]] = {}
_current_language: str = DEFAULT_LANGUAGE


def _load_translations(lang: str) -> Dict[str, str]:
    """번역 파일을 로드합니다."""
    translation_file = os.path.join(TRANSLATIONS_DIR, f"{lang}.json")
    
    if not os.path.exists(translation_file):
        # 번역 파일이 없으면 기본 언어로 폴백
        if lang != DEFAULT_LANGUAGE:
            return _load_translations(DEFAULT_LANGUAGE)
        return {}
    
    try:
        with open(translation_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"[WARNING] Failed to load translation file {translation_file}: {e}")
        if lang != DEFAULT_LANGUAGE:
            return _load_translations(DEFAULT_LANGUAGE)
        return {}


def set_language(lang: str):
    """언어를 설정하고 번역을 로드합니다."""
    global _current_language, _translations
    
    if lang not in SUPPORTED_LANGUAGES:
        lang = DEFAULT_LANGUAGE
    
    _current_language = lang
    
    # 번역 로드
    _translations[lang] = _load_translations(lang)
    
    # 설정에 저장
    settings = load_settings()
    settings["language"] = lang
    save_settings(settings)


def get_language() -> str:
    """현재 설정된 언어를 반환합니다."""
    return _current_language


def init_i18n():
    """i18n 시스템을 초기화합니다. 설정에서 언어를 로드합니다."""
    settings = load_settings()
    lang = settings.get("language", DEFAULT_LANGUAGE)
    set_language(lang)


def t(key: str, default: Optional[str] = None) -> str:
    """
    번역 키를 번역된 문자열로 변환합니다.
    
    Args:
        key: 번역 키 (예: "app.title")
        default: 번역이 없을 때 사용할 기본값
    
    Returns:
        번역된 문자열 또는 기본값
    """
    if _current_language not in _translations:
        _translations[_current_language] = _load_translations(_current_language)
    
    translation = _translations.get(_current_language, {}).get(key)
    
    if translation:
        return translation
    
    # 번역이 없으면 기본값 반환
    if default:
        return default
    
    # 기본값도 없으면 키 반환
    return key


# 초기화
init_i18n()





