# ExcelReportGenerator

자동 엑셀 리포트 생성기 - 데이터 분석 및 시각화 자동화 도구

## 📋 개요

ExcelReportGenerator는 Excel 파일을 자동으로 분석하고, 전문적인 리포트와 시각화 그래프를 생성하는 데스크톱 애플리케이션입니다.

### 주요 기능

- 📊 **자동 데이터 분석**: Excel 파일을 업로드하면 자동으로 데이터 분석 수행
- 📈 **시각화 생성**: 다양한 차트와 그래프 자동 생성
- 📝 **리포트 생성**: 분석 결과를 포함한 전문적인 Excel 리포트 생성
- 🎨 **직관적인 GUI**: 사용하기 쉬운 그래픽 인터페이스
- 🌙 **다크 모드**: 눈의 피로를 줄이는 다크 테마 지원
- 📦 **배치 처리**: 여러 파일을 한 번에 처리
- ⚙️ **설정 저장**: 사용자 설정 자동 저장 및 복원

## 🚀 빠른 시작

### 설치

#### macOS

1. `ExcelReportGenerator.dmg` 파일을 다운로드
2. DMG 파일을 열고 앱을 Applications 폴더로 드래그
3. 앱 실행 (보안 경고가 나타나면 시스템 설정에서 허용)

#### Windows

1. `ExcelReportGenerator.exe` 파일을 다운로드
2. 실행 파일을 더블클릭하여 설치/실행
3. Windows Defender 경고가 나타나면 "추가 정보" → "실행" 클릭

### 사용 방법

1. 앱 실행
2. "파일 선택" 버튼을 클릭하여 Excel 파일 선택
3. 분석 옵션 설정 (선택사항)
4. "리포트 생성" 버튼 클릭
5. 생성된 리포트 확인

## 📦 개발자용 설치

### 요구사항

- Python 3.9 이상
- pip

### 설치

```bash
# 저장소 클론
git clone https://github.com/yourusername/excel-report-generator.git
cd excel-report-generator

# 의존성 설치
pip install -r requirements.txt

# 개발 모드 설치
pip install -e .
```

### 실행

```bash
# GUI 실행
python -m excel_report_generator

# 또는
excel-report
```

## 🛠️ 빌드

자체 빌드 방법은 [DEPLOYMENT.md](DEPLOYMENT.md)를 참조하세요.

```bash
# macOS 앱 빌드
python build_app.py --platform mac

# Windows 앱 빌드
python build_app.py --platform win
```

## 📖 문서

- [크몽 판매 가이드](SELLING_GUIDE.md) - 크몽 판매를 위한 실용 가이드
- [사용자 가이드](USER_GUIDE.md) - 구매자를 위한 사용 설명서
- [배포 가이드](DEPLOYMENT.md) - 앱 빌드 및 배포 방법
- [변경 이력](CHANGELOG.md) - 버전별 변경사항

## 🐛 문제 해결

### macOS에서 "앱이 손상되어 열 수 없습니다" 오류

1. 시스템 설정 → 보안 및 개인 정보 보호
2. "확인되지 않은 개발자의 앱 허용" 클릭
3. 또는 터미널에서 다음 명령 실행:
   ```bash
   sudo xattr -rd com.apple.quarantine /Applications/ExcelReportGenerator.app
   ```

### Windows에서 실행되지 않음

- 관리자 권한으로 실행 시도
- 바이러스 백신 소프트웨어 예외 목록에 추가
- Windows Defender에서 허용

## 📄 라이선스

이 소프트웨어는 개인/비상업적 용도로 사용 가능합니다. 상업적 용도는 별도 문의 바랍니다.

## 📧 지원

문제가 발생하거나 질문이 있으시면:
- 크몽 메시지로 문의해주세요 (크몽 구매자)
- 또는 이메일로 문의해주세요

## 🙏 감사의 말

이 프로젝트는 다음 오픈소스 라이브러리를 사용합니다:

- [pandas](https://pandas.pydata.org/) - 데이터 분석
- [matplotlib](https://matplotlib.org/) - 시각화
- [openpyxl](https://openpyxl.readthedocs.io/) - Excel 파일 처리
- [seaborn](https://seaborn.pydata.org/) - 통계 시각화

---

© 2025 ExcelReportGenerator. All rights reserved.

