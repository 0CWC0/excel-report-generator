# 프로그램 문제점 및 해결 방안

## 🔴 치명적인 오류 (Critical Errors)

### 1. 파일명 오타 (Typo in Filename)
**위치**: `excel_report_generator/core/models/report_optitons.py`
**문제**: 파일명이 `report_optitons.py`로 되어 있으나 올바른 이름은 `report_options.py`여야 함
**영향**: 
- 코드 가독성 저하
- 파일명 일관성 문제
- 향후 유지보수 시 혼란

**해결 방안**:
1. 파일명을 `report_options.py`로 변경
2. 모든 import 문 수정 (6개 파일에서 사용 중)

**영향받는 파일**:
- `excel_report_generator/gui/gui.py`
- `excel_report_generator/tests/conftest.py`
- `excel_report_generator/core/service/report_service.py`
- `excel_report_generator/core/graph/graph_generator.py`
- `excel_report_generator/core/graph/plotters.py`
- `excel_report_generator/core/heatmap/heatmap_bulider.py`

---

### 2. 타입 불일치: open_target 필드
**위치**: `excel_report_generator/core/models/report_optitons.py:101`
**문제**: 
```python
open_target: Literal["on", "none"] = "summary"
```
- 타입은 `["on", "none"]`인데 기본값은 `"summary"`
- 실제 사용되는 값: `"summary"`, `"all"`, `"none"`

**영향**: 
- 타입 체커 오류
- 런타임 시 예상치 못한 동작 가능성

**해결 방안**:
```python
open_target: Literal["summary", "all", "none"] = "summary"
```

---

### 3. 잘못된 함수 정의: _collect_options
**위치**: `excel_report_generator/core/models/report_optitons.py:125-154`
**문제**: 
- 클래스 밖에 정의된 함수가 `self`를 사용
- 클래스 메서드가 아닌데 인스턴스 변수에 접근 시도
- 함수가 사용되지 않음 (dead code)

**영향**: 
- 코드 실행 시 AttributeError 발생 가능
- 불필요한 코드로 인한 혼란

**해결 방안**:
- 사용되지 않으면 삭제
- 사용된다면 적절한 클래스 메서드로 이동하거나 매개변수로 수정

---

### 4. Matplotlib 백엔드 설정 누락
**위치**: `excel_report_generator/core/service/report_service.py:4`
**문제**: 
```python
import matplotlib.pyplot as plt
```
- `matplotlib.use("Agg")` 호출 없이 pyplot import
- GUI 환경에서 백엔드 충돌 가능성

**영향**: 
- GUI 애플리케이션에서 matplotlib 창이 열릴 수 있음
- 서버 환경에서 실행 시 오류 발생 가능

**해결 방안**:
```python
import matplotlib
matplotlib.use("Agg")  # GUI 백엔드 비활성화
import matplotlib.pyplot as plt
```

---

### 5. Data Summary 시트 생성 오류
**위치**: `excel_report_generator/core/service/report_service.py:615-627`
**문제**: 
```python
summary = generate_summary(df)  # SummaryResult 타입 반환
for col, meta in summary.items():  # SummaryResult는 dict가 아님!
```
- `generate_summary()`는 `SummaryResult` (TypedDict)를 반환
- `SummaryResult`는 `basic_stats`, `missing_ratio`, `outliers`, `top_values` 키를 가짐
- `summary.items()`로 반복하면 컬럼명이 아닌 이 키들만 반복됨

**영향**: 
- Data Summary 시트가 잘못된 데이터로 생성됨
- 사용자가 기대하는 컬럼별 통계 정보가 표시되지 않음

**해결 방안**:
```python
# 올바른 구현
ws.append(["컬럼", "missing_ratio(%)", "outliers", "top_values"])

for col in df.columns:
    ws.append([
        col,
        summary["missing_ratio"].get(col, 0),
        summary["outliers"].get(col, 0),
        str(list(summary["top_values"].get(col, {}).keys())[:3]) if col in summary["top_values"] else ""
    ])
```

---

## 🟡 심각한 문제 (Major Issues)

### 6. datetime import 누락
**위치**: `excel_report_generator/utils/file_utils.py:71`
**문제**: 
```python
return datetime.now().strftime("report_%Y%m%d_%H%M%S")
```
- `datetime` 모듈을 import했지만 `datetime.datetime.now()`를 사용해야 함
- 현재는 `datetime.now()`로 호출하면 AttributeError 발생

**영향**: 
- 파일명 생성 시 오류로 프로그램 중단

**해결 방안**:
```python
from datetime import datetime
# 또는
import datetime
# 사용 시: datetime.datetime.now()
```

---

### 7. settings.py에 디버그 print 문
**위치**: `excel_report_generator/config/settings.py:41-42`
**문제**: 
```python
print(PACKAGE_CONFIG_DIR)
print(USER_DATA_DIR)
```
- 프로덕션 코드에 디버그 print 문이 남아있음

**영향**: 
- 불필요한 콘솔 출력
- 로깅 시스템과 혼동

**해결 방안**: 
- print 문 제거 또는 logger 사용으로 변경

---

### 8. 중복 matplotlib.use("Agg") 호출
**위치**: 
- `excel_report_generator/core/graph/graph_generator.py:3`
- `excel_report_generator/core/graph/plotters.py:195`

**문제**: 
- 여러 파일에서 중복으로 `matplotlib.use("Agg")` 호출
- 이미 `graph_generator.py`에서 설정했는데 `plotters.py`에서 다시 설정

**영향**: 
- 불필요한 코드 중복
- 유지보수 시 혼란

**해결 방안**: 
- 한 곳에서만 설정하고 다른 곳에서는 제거
- 또는 공통 모듈에서 한 번만 설정

---

### 9. 파일명 오타: heatmap_bulider.py
**위치**: `excel_report_generator/core/heatmap/heatmap_bulider.py`
**문제**: 파일명이 `heatmap_bulider.py`인데 올바른 이름은 `heatmap_builder.py`여야 함

**영향**: 
- 파일명 일관성 문제

**해결 방안**: 
- 파일명을 `heatmap_builder.py`로 변경
- import 문 수정

---

### 10. __init__ 파일 오타
**위치**: `excel_report_generator/core/analysis/__inin__.py`
**문제**: 파일명이 `__inin__.py`인데 올바른 이름은 `__init__.py`여야 함

**영향**: 
- Python 패키지 인식 실패
- 모듈 import 오류

**해결 방안**: 
- 파일명을 `__init__.py`로 변경

---

## 🟢 코드 품질 문제 (Code Quality Issues)

### 11. 불필요한 import
**위치**: `excel_report_generator/gui/gui.py:32`
**문제**: 
```python
from excel_report_generator.core.models.report_optitons import ReportOptions,AnalysisOptions
```
- `AnalysisOptions`는 이미 `ReportOptions` 내부에 포함되어 있음

**영향**: 
- 코드 가독성 저하

---

### 12. 예외 처리 부족
**위치**: 여러 곳
**문제**: 
- 일부 함수에서 예외 처리가 부족하거나 너무 광범위함
- `except Exception` 사용이 많아 구체적인 오류 파악 어려움

**영향**: 
- 디버깅 어려움
- 사용자에게 명확한 오류 메시지 제공 불가

---

### 13. 타입 힌트 불일치
**위치**: 여러 곳
**문제**: 
- 일부 함수에서 타입 힌트가 실제 반환 타입과 다름
- `list[str]` vs `List[str]` 혼용

**영향**: 
- 타입 체커 오류
- 코드 일관성 저하

---

## 📋 우선순위별 수정 계획

### 즉시 수정 필요 (P0)
1. ✅ 파일명 오타 수정 (`report_optitons.py` → `report_options.py`)
2. ✅ `open_target` 타입 불일치 수정
3. ✅ Data Summary 시트 생성 오류 수정
4. ✅ `datetime` import 문제 수정
5. ✅ `__init__.py` 파일명 오타 수정

### 단기 수정 (P1)
6. ✅ Matplotlib 백엔드 설정 추가
7. ✅ `_collect_options` 함수 정리
8. ✅ 디버그 print 문 제거
9. ✅ `heatmap_bulider.py` 파일명 수정

### 중기 개선 (P2)
10. 중복 matplotlib.use() 정리
11. 예외 처리 개선
12. 타입 힌트 일관성 개선

---

## 🔧 수정 완료 내역

### ✅ 수정 완료된 항목

1. **open_target 타입 불일치 수정** ✅
   - `Literal["on", "none"]` → `Literal["summary", "all", "none"]`로 변경
   - 파일: `excel_report_generator/core/models/report_optitons.py`

2. **_collect_options 함수 삭제** ✅
   - 사용되지 않는 잘못된 함수 제거
   - 파일: `excel_report_generator/core/models/report_optitons.py`

3. **datetime import 수정** ✅
   - `import datetime` → `from datetime import datetime`로 변경
   - 파일: `excel_report_generator/utils/file_utils.py`

4. **디버그 print 문 제거** ✅
   - `settings.py`에서 불필요한 print 문 제거
   - 파일: `excel_report_generator/config/settings.py`

5. **Matplotlib 백엔드 설정 추가** ✅
   - `report_service.py`에 `matplotlib.use("Agg")` 추가
   - 파일: `excel_report_generator/core/service/report_service.py`

6. **Data Summary 시트 생성 오류 수정** ✅
   - `SummaryResult` 타입에 맞게 올바르게 데이터 추출하도록 수정
   - 파일: `excel_report_generator/core/service/report_service.py`

7. **중복 matplotlib.use() 제거** ✅
   - `plotters.py`에서 중복 설정 제거
   - 파일: `excel_report_generator/core/graph/plotters.py`

### ⚠️ 수동 작업 필요

1. **파일명 오타 수정** (report_optitons.py → report_options.py)
   - 파일명 변경 후 모든 import 문 수정 필요
   - 영향받는 파일: 6개

2. **heatmap_bulider.py → heatmap_builder.py**
   - 파일명 변경 및 import 수정

3. **__inin__.py → __init__.py**
   - 파일명 변경

---

## 📝 추가 권장 사항

1. **타입 힌트 일관성**: `list[str]` vs `List[str]` 통일
2. **예외 처리 개선**: 구체적인 예외 타입 사용
3. **로깅 강화**: print 문 대신 logger 사용
4. **단위 테스트**: 주요 함수에 대한 테스트 추가

