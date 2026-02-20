# build_exe_mac.py
import os
import PyInstaller.__main__

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
MAIN = os.path.join(BASE_DIR, "excel_report_generator", "__main__.py")

# 아이콘 파일(.icns) 있으면 지정, 없으면 None
ICON_PATH = os.path.join(BASE_DIR, "app.icns")  # 준비한 아이콘 경로

datas = [
    f"{os.path.join(BASE_DIR, 'excel_report_generator', 'config')}:{os.path.join('excel_report_generator', 'config')}",
    f"{os.path.join(BASE_DIR, 'excel_report_generator', 'data')}:{os.path.join('excel_report_generator', 'data')}",
    # 필요하면 더 추가
]

args = [
    MAIN,
    "--name=ExcelReportGenerator",
    "--onedir",
    "--windowed",
    "--noconfirm",
]

# add-data 항목
for d in datas:
    args.append(f"--add-data={d}")

# 수집 옵션 (pandas/openpyxl 등)
args += [
    "--collect-all=pandas",
    "--collect-all=openpyxl",
]

if os.path.exists(ICON_PATH):
    args += [f"--icon={ICON_PATH}"]

print("Running PyInstaller with args:", args)
PyInstaller.__main__.run(args)
