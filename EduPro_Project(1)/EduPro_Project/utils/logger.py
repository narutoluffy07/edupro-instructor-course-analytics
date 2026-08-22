"""
utils/logger.py
----------------
Shared logging configuration. All preprocessing / ingestion / analytics
operations log through this so the pipeline has an auditable trail.
"""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler

from config import LOG_FILE, LOG_LEVEL


def get_logger(name: str) -> logging.Logger:
    """Return a configured logger that writes to both console and a rotating file."""
    logger = logging.getLogger(name)
    if logger.handlers:
        # Already configured (avoid duplicate handlers on Streamlit re-runs)
        return logger

    logger.setLevel(LOG_LEVEL)
    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(fmt)
    logger.addHandler(console_handler)

    file_handler = RotatingFileHandler(LOG_FILE, maxBytes=2_000_000, backupCount=3)
    file_handler.setFormatter(fmt)
    logger.addHandler(file_handler)

    logger.propagate = False
    return logger
