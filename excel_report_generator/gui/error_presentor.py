from excel_report_generator.core.errors.error_code import ErrorCode

ERROR_UI_MAP = {
    ErrorCode.FILE_LOAD_FAILED: {
        "title": "파일을 열 수 없습니다",
        "message": "엑셀 파일을 읽는 중 문제가 발생했습니다.",
        "hint": "파일이 열려 있지 않은지, 손상되지 않았는지 확인해주세요.",
        "level": "error",
    },
    ErrorCode.EMPTY_DATAFRAME: {
        "title": "데이터가 없습니다",
        "message": "선택한 파일에 분석할 데이터가 없습니다.",
        "hint": "내용이 있는 시트를 선택하거나 다른 파일을 선택해주세요.",
        "level": "error",
    },
    ErrorCode.NO_NUMERIC_COLUMNS: {
        "title": "숫자 데이터 없음",
        "message": "숫자 컬럼이 없어 분석을 진행할 수 없습니다.",
        "hint": "숫자 데이터가 포함된 열을 추가하거나 다른 파일을 선택해주세요.",
        "level": "error",
    },
    ErrorCode.ANALYSIS_FAILED: {
        "title": "분석 실패",
        "message": "데이터 분석 중 오류가 발생했습니다.",
        "hint": "데이터 형식을 확인한 뒤 다시 시도해주세요.",
        "level": "error",
    },
}


def present_error(error: dict) -> dict:
    """
    error dict → GUI용 메시지 변환
    """
    code = error.get("code")

    ui = ERROR_UI_MAP.get(code, {
        "title": "알 수 없는 오류",
        "message": error.get("message", "문제가 발생했습니다."),
        "hint": error.get("hint"),
        "level": "error",
    })

    return {
        "title": ui["title"],
        "message": ui["message"],
        "hint": ui.get("hint"),
        "level": ui["level"],
    }
