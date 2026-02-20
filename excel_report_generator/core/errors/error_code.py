from enum import Enum,auto

class ErrorCode(Enum):
    FILE_LOAD_FAILED = auto()
    EMPTY_DATAFRAME = auto()
    NO_NUMERIC_COLUMNS = auto()
    ANALYSIS_FAILED = auto()
