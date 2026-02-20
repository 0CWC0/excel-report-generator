#!/usr/bin/env python3
"""
결과 확인이 쉬운 테스트용 엑셀 파일 1개 생성.
- 경로: data/raw/verify_me.xlsx (프로젝트 기준)
- 검증: 리포트 생성 후 요약에서 [수량 합계=15, 금액 합계=1,500] 인지 확인하면 됨.
"""
import os
import sys

# 프로젝트 루트 기준
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

import pandas as pd

OUTPUT = os.path.join(ROOT, "data", "raw", "verify_me.xlsx")

df = pd.DataFrame({
    "날짜": ["2024-01-01", "2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05"],
    "항목": ["A상품", "B상품", "C상품", "D상품", "E상품"],
    "수량": [1, 2, 3, 4, 5],   # 합계 15
    "금액": [100, 200, 300, 400, 500],  # 합계 1,500
})

os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
df.to_excel(OUTPUT, index=False)
print(f"생성됨: {OUTPUT}")
print("검증 포인트: 수량 합계=15, 금액 합계=1,500")
