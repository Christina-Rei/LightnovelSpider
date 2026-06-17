"""Configuration for the BGM.tv light novel spider."""

from __future__ import annotations

import logging
from pathlib import Path

BASE_URL = "https://bgm.tv/book/tag/%E8%BD%BB%E5%B0%8F%E8%AF%B4"
REQUEST_TIMEOUT = 10
RETRY_TIMES = 3
# Rate-limit delays are in seconds.
RATE_LIMIT_MIN_DELAY = 2
RATE_LIMIT_MAX_DELAY = 3
# Backoff delays are in seconds.
BACKOFF_BASE_SECONDS = 2
BACKOFF_JITTER_MIN_SECONDS = 0.1
BACKOFF_JITTER_MAX_SECONDS = 0.5
MAX_REVIEWS_PER_NOVEL = 3
TITLE_FALLBACK_PREFIX = "subject_"
OUTPUT_DIR = Path("./output")

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
]

LOG_LEVEL = logging.INFO
LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
LOG_FILE_NAME = "spider.log"


def get_logging_handlers(log_file: Path) -> list[logging.Handler]:
    """Build console and file handlers for the scraper."""
    return [
        logging.StreamHandler(),
        logging.FileHandler(log_file, encoding="utf-8"),
    ]
