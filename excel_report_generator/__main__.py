"""
ExcelReportGenerator 메인 진입점
"""
import sys


def main():
    """메인 함수 - CLI 진입점"""
    # macOS: tkinter filedialog가 NSOpenPanel 사용 시 나는 Cocoa 경고 1줄만 숨김 (앱 동작에는 영향 없음)
    if sys.platform == "darwin":
        _orig_stderr = sys.stderr
        class _StderrFilter:
            def __init__(self, target):
                self._target = target
            def write(self, msg):
                if "NSOpenPanel" in msg and "overrides the method identifier" in msg and "NSWindow" in msg:
                    return
                self._target.write(msg)
            def flush(self):
                self._target.flush()
        sys.stderr = _StderrFilter(_orig_stderr)

    from excel_report_generator.gui.gui import start_gui
    start_gui()


if __name__ == "__main__":
    main()