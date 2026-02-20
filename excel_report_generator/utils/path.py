import os
import sys
import subprocess
import logging

logger = logging.getLogger(__name__)

def open_path(path: str):
    if not path:
        return
    try:
        if sys.platform.startswith("darwin"):      # macOS
            subprocess.call(["open", path])
        elif os.name == "nt":                       # Windows
            os.startfile(path)
        else:                                       # Linux
            subprocess.call(["xdg-open", path])
    except Exception as e:
        logger.warning(f"open_path failed: {e}")
