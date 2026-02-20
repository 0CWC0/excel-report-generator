#!/bin/bash
set -e

APP_NAME="ExcelReportGenerator"
DIST_DIR="dist"
APP_PATH="${DIST_DIR}/${APP_NAME}.app"
DMG_NAME="${APP_NAME}.dmg"
TMP_DIR="dmg_temp"

if [ ! -d "$APP_PATH" ]; then
  echo "Cannot find app at ${APP_PATH}. Build it first (run build_exe_mac.py)."
  exit 1
fi

# 임시 디렉토리 준비
rm -rf "${TMP_DIR}"
mkdir -p "${TMP_DIR}"
cp -R "${APP_PATH}" "${TMP_DIR}/"

# (선택) Applications 링크 생성 화면 편의
mkdir -p "${TMP_DIR}/__MACOSX"
ln -s /Applications "${TMP_DIR}/Applications"

# DMG 생성 (압축형)
hdiutil create -volname "${APP_NAME}" -srcfolder "${TMP_DIR}" -ov -format UDZO "${DMG_NAME}"

# 정리
rm -rf "${TMP_DIR}"

echo "DMG created: ${DMG_NAME}"
