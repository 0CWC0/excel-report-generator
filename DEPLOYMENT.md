# 배포 가이드 (Deployment Guide)

ExcelReportGenerator 앱을 배포하기 위한 가이드입니다.

## 목차

1. [빌드 준비](#빌드-준비)
2. [macOS 앱 빌드](#macos-앱-빌드)
3. [Windows 앱 빌드](#windows-앱-빌드)
4. [코드 서명 및 공증](#코드-서명-및-공증)
5. [배포 패키징](#배포-패키징)
6. [배포 체크리스트](#배포-체크리스트)

## 빌드 준비

### 1. 의존성 설치

```bash
# 프로젝트 의존성 설치
pip install -r requirements.txt

# 개발 의존성 포함 설치
pip install -r requirements.txt
pip install PyInstaller
```

### 2. 환경 확인

```bash
# 빌드 스크립트로 의존성 확인
python build_app.py --check-deps
```

## macOS 앱 빌드

### 기본 빌드

```bash
# macOS 앱 빌드
python build_app.py --platform mac

# 빌드된 앱 위치: dist/ExcelReportGenerator.app
```

### DMG 파일 생성

```bash
# DMG 파일 생성 (배포용)
python build_app.py --platform mac --dmg

# 또는 직접 실행
bash build_dmg.sh
```

### 코드 서명 (선택사항)

앱스토어나 공식 배포를 위해서는 코드 서명이 필요합니다:

```bash
# 개발자 인증서로 서명
codesign --deep --force --verify --verbose \
  --sign "Developer ID Application: Your Name" \
  dist/ExcelReportGenerator.app

# 서명 확인
codesign --verify --verbose dist/ExcelReportGenerator.app
spctl --assess --verbose dist/ExcelReportGenerator.app
```

### 공증 (Notarization) - macOS 10.14.5 이상

```bash
# 앱 공증 (Apple Developer 계정 필요)
xcrun notarytool submit ExcelReportGenerator.dmg \
  --apple-id your-email@example.com \
  --team-id YOUR_TEAM_ID \
  --password YOUR_APP_SPECIFIC_PASSWORD \
  --wait

# 공증 확인
xcrun notarytool history --apple-id your-email@example.com --team-id YOUR_TEAM_ID
```

## Windows 앱 빌드

### 기본 빌드

```bash
# Windows 실행 파일 빌드
python build_app.py --platform win

# 빌드된 실행 파일 위치: dist/ExcelReportGenerator.exe
```

### 코드 서명 (선택사항)

Windows에서도 코드 서명을 권장합니다:

```powershell
# 인증서로 서명 (SignTool 필요)
signtool sign /f "path/to/certificate.pfx" /p "password" /t http://timestamp.digicert.com dist/ExcelReportGenerator.exe
```

## 배포 패키징

### macOS DMG 구조

```
ExcelReportGenerator.dmg
├── ExcelReportGenerator.app
└── Applications (심볼릭 링크)
```

### Windows 설치 패키지

Windows용 설치 프로그램을 만들려면 다음 도구를 사용할 수 있습니다:
- **Inno Setup** (무료, 추천)
- **NSIS** (무료)
- **WiX Toolset** (Microsoft 공식)

## 배포 체크리스트

### 빌드 전

- [ ] 버전 번호 업데이트 (`excel_report_generator/__version__.py`)
- [ ] CHANGELOG.md 업데이트
- [ ] 라이선스 정보 확인
- [ ] 아이콘 파일 확인 (`app.icns` 또는 `icon.icns`)
- [ ] 모든 테스트 통과 확인

### 빌드 후

- [ ] 앱이 정상적으로 실행되는지 확인
- [ ] 모든 기능 테스트
- [ ] 파일 크기 확인 (너무 크면 최적화 필요)
- [ ] 의존성 누락 확인
- [ ] 아이콘 표시 확인

### 배포 전

- [ ] 코드 서명 완료 (선택사항)
- [ ] 공증 완료 (macOS, 선택사항)
- [ ] 바이러스 스캔 (Windows)
- [ ] 다운로드 링크 준비
- [ ] 사용자 가이드 작성
- [ ] 지원 이메일/문서 준비

## 문제 해결

### 빌드 오류

1. **모듈을 찾을 수 없음**: `hiddenimports`에 추가
2. **데이터 파일 누락**: `datas`에 경로 추가
3. **앱이 실행되지 않음**: 콘솔 모드로 빌드하여 오류 확인 (`console=True`)

### 실행 오류

1. **경로 문제**: `resource_path()` 함수 확인
2. **권한 문제**: 실행 권한 확인 (`chmod +x`)
3. **의존성 문제**: 필요한 라이브러리 확인

## 추가 리소스

- [PyInstaller 문서](https://pyinstaller.org/)
- [macOS 코드 서명 가이드](https://developer.apple.com/documentation/security/notarizing_macos_software_before_distribution)
- [Windows 코드 서명 가이드](https://docs.microsoft.com/en-us/windows/win32/seccrypto/cryptography-tools)

