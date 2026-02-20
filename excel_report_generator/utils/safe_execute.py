from functools import wraps
from excel_report_generator.utils.logger import setup_logger

logger = setup_logger(__name__)

def safe_execute(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            logger.info(f"Running: {fn.__name__}")
            return fn(*args, **kwargs)
        except Exception as e:
            logger.exception(f"Error in {fn.__name__}: {e}")
            logger.exception(e)
            raise RuntimeError(f"{fn.__name__} failed: {str(e)}")
    return wrapper
