import tkinter as tk
from excel_report_generator.gui import FullReportGUI   # 네 기존 GUI

class AppShell(tk.Tk):
    def __init__(self):
        super().__init__()

        self.report_gui = None

    def open_report_ui(self, file_path: str):
        if self.report_gui is None:
            self.report_gui = FullReportGUI(self)
        self.report_gui.run_file(file_path)
