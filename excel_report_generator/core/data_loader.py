# core/data_loader.py
import os
import pandas as pd
import re
from excel_report_generator.config.settings import RAW_DATA_DIR
from excel_report_generator.utils.logger import setup_logger
from excel_report_generator.utils.file_utils import ensure_dir, normalize_date_columns

logger = setup_logger(__name__)

# 날짜처럼 보이는 패턴 (YYYY-MM-DD 등)
DATE_REGEX = re.compile(r"\d{1,4}[-./]\d{1,2}[-./]\d{1,4}")


def clean_datetime_columns(df):
    """
    숫자열, ID열, index열 등은 절대 날짜로 시도하지 않는다.
    날짜 패턴이 30% 이상 있을 때만 datetime 변환을 시도한다.
    pandas의 경고(UserWarning: Could not infer format)는 모두 억제한다.
    """
    
    import warnings
    
    for col in df.columns:
        sr = df[col]
        
        # 1) 숫자 dtype → 스킵
        if pd.api.types.is_numeric_dtype(sr):
            continue
        
        # 2) 전체가 숫자 문자열이면 스킵
        str_sr = sr.astype(str).str.strip()
        if str_sr.str.fullmatch(r"\d+").sum() >= len(sr) * 0.7:
            continue
        
        # 3) 날짜 패턴 포함 비율 계산
        match_ratio = str_sr.apply(lambda x: bool(DATE_REGEX.search(x))).mean()
        if match_ratio < 0.3:
            continue
        
        # 4) 추측 파싱으로 인한 Warning 억제
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            try:
                # pandas < 2.0
                converted = pd.to_datetime(str_sr, errors="coerce", infer_datetime_format=False)
            except TypeError:
                # pandas >= 2.0
                converted = pd.to_datetime(str_sr, errors="coerce")
                
        # 5) 성공률 30% 이상만 반영
        if converted.notna().mean() >= 0.3:
            df[col] = converted
    
    return df


def _load_csv_with_encoding(file_path: str) -> pd.DataFrame:
    """
    CSV 파일을 여러 인코딩으로 시도하여 읽기
    한글 처리를 위해 다양한 인코딩 지원
    """
    # 시도할 인코딩 리스트 (우선순위 순)
    encodings = [
        'utf-8-sig',  # UTF-8 with BOM (Excel에서 저장한 CSV)
        'utf-8',      # UTF-8
        'cp949',      # Windows 한글 (EUC-KR 확장)
        'euc-kr',     # Unix/Linux 한글
        'latin1',     # 서유럽 (fallback)
        'iso-8859-1', # ISO 표준
    ]
    
    last_error = None
    
    for encoding in encodings:
        try:
            logger.debug(f"Trying to read CSV with encoding: {encoding}")
            df = pd.read_csv(file_path, encoding=encoding, dtype=str)
            logger.info(f"✓ Successfully loaded CSV with encoding: {encoding}")
            return df
        except (UnicodeDecodeError, UnicodeError) as e:
            last_error = e
            logger.debug(f"✗ Failed with {encoding}: {str(e)[:50]}")
            continue
        except Exception as e:
            # 다른 예외는 즉시 raise
            raise
    
    # 모든 인코딩 실패
    raise UnicodeDecodeError(
        'multiple',
        b'',
        0,
        1,
        f"모든 인코딩 시도 실패. 마지막 오류: {last_error}"
    )


def _load_excel_with_engine(file_path: str, ext: str) -> pd.DataFrame:
    """
    Excel 파일을 적절한 엔진으로 읽기
    .xlsx → openpyxl / .xls → xlrd 자동 선택
    """
    if ext == '.xlsx':
        # 최신 Excel 형식
        try:
            logger.debug("Loading .xlsx with openpyxl engine")
            return pd.read_excel(file_path, engine='openpyxl', dtype=str)
        except Exception as e:
            logger.warning(f"openpyxl failed, trying default engine: {e}")
            return pd.read_excel(file_path, dtype=str)
    
    elif ext == '.xls':
        # 구형 Excel 형식
        try:
            logger.debug("Loading .xls with xlrd engine")
            return pd.read_excel(file_path, engine='xlrd', dtype=str)
        except Exception as e:
            logger.warning(f"xlrd failed, trying default engine: {e}")
            # xlrd 없으면 default 엔진 시도
            return pd.read_excel(file_path, dtype=str)
    
    else:
        # 기타 (xlsm, xlsb 등)
        return pd.read_excel(file_path, dtype=str)


def load_data(file_name: str) -> pd.DataFrame:
    """
    data/raw/<file_name> 에서 파일을 읽어 DataFrame으로 반환.
    CSV, XLSX, XLS 자동 인식. 파일 없으면 FileNotFoundError.
    
    한글 파일명/내용 완벽 지원:
    - CSV: utf-8-sig, cp949, euc-kr 등 자동 감지
    - Excel: .xlsx/.xls 엔진 자동 선택
    """
    ensure_dir(RAW_DATA_DIR)
    
    # 파일 경로 정규화 (한글 경로 처리)
    file_path = os.path.normpath(os.path.join(RAW_DATA_DIR, file_name))
    
    if not os.path.exists(file_path):
        logger.error(f"File not found: {file_path}")
        raise FileNotFoundError(f"파일을 찾을 수 없습니다: {file_path}")
    
    ext = os.path.splitext(file_path)[1].lower()
    
    logger.info(f"Loading file: {file_name} (ext={ext})")
    
    try:
        
        # CSV & TXT
        if ext in [".csv", ".txt"]:
            df = _load_csv_with_encoding(file_path)
        
        # Excel 형식
        elif ext in [".xlsx", ".xls", ".xlsm", ".xlsb"]:
            df = _load_excel_with_engine(file_path, ext)
        
        else:
            raise ValueError(f"지원하지 않는 파일 형식입니다: {ext}")
        
        # DataFrame 검증
        if df.empty:
            raise ValueError("파일이 비어있습니다")
        
        logger.info(f"✓ Raw data loaded: {df.shape[0]} rows × {df.shape[1]} cols")
        
        # DataFrame 가공 (딱 한번만 사용해야함!)
        df = normalize_date_columns(df)
        df = clean_datetime_columns(df)
        
        # 숫자 변환 시도
        for col in df.columns:
            try:
                df[col] = pd.to_numeric(df[col])
            except (ValueError, TypeError):
                # 숫자로 못 바꾸는 컬럼은 그대로 둔다
                pass
        
        logger.info(f"✓ DataFrame processed: {df.shape[0]} rows × {df.shape[1]} cols")
        
        return df
    
    except FileNotFoundError:
        raise
    except UnicodeDecodeError as e:
        logger.exception(f"인코딩 오류: {file_path}")
        raise RuntimeError(
            f"파일 인코딩을 읽을 수 없습니다.\n"
            f"파일: {file_name}\n"
            f"오류: {str(e)}\n"
            f"→ 파일을 UTF-8 또는 CP949로 다시 저장해보세요."
        )
    except Exception as e:
        logger.exception(f"Failed to load file: {file_path}")
        raise RuntimeError(f"파일 로딩 실패: {file_name}\n오류: {str(e)}")