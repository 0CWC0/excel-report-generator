import logging
from excel_report_generator.config.settings import LOG_DIR


def setup_logger(name: str):
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    # 중복 핸들러 방지
    if logger.handlers:
        return logger
    file_handler = logging.FileHandler(f"{LOG_DIR}/app.log", encoding='utf-8')

    formatter = logging.Formatter('[%(asctime)s] [%(levelname)s] %(name)s - %(message)s')
    file_handler.setFormatter(formatter)

    logger.addHandler(file_handler)

    return logger