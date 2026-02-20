from excel_report_generator.core.errors.error_code import ErrorCode

def make_error(code: ErrorCode, message: str, hint: str | None = None) -> dict:
    return {
        "code": code,
        "message": message,
        "hint": hint,
    }


def init_result(file_name: str) -> dict:
    return {
        "success": False,
        "analysis_completed": False,
        "file_name": file_name,

        "analysis": None,
        "insights": [],
        "insight_actions": [],

        "graphs": {
            "success": False,
            "files": [],
            "output_dir": None,
        },

        "graph_summary": None,
        "graph_summary_text": "",

        "errors": [],
        "warnings": [],

        "summary_path": None,
        "overview_pdf_path": None,
    }
