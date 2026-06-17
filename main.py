"""Entry point for scraping light novel data from BGM.tv."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import config
from spider import LightNovelSpider


def positive_int(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("max-pages must be >= 1")
    return parsed


def setup_logging(output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    log_file = output_dir / config.LOG_FILE_NAME

    logging.basicConfig(
        level=config.LOG_LEVEL,
        format=config.LOG_FORMAT,
        handlers=config.get_logging_handlers(log_file),
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Scrape light novels from BGM.tv")
    parser.add_argument("--max-pages", type=positive_int, default=1, help="Maximum list pages to scrape")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=config.OUTPUT_DIR,
        help="Directory where CSV files and logs are written",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    setup_logging(args.output_dir)

    logger = logging.getLogger("main")
    spider = LightNovelSpider()

    logger.info("Starting scraping workflow")
    result = spider.scrape(max_pages=args.max_pages)

    spider.save_csv(
        args.output_dir / "light_novels.csv",
        [
            "Cover_URL",
            "Title",
            "Rating",
            "Author",
            "Series",
            "Status",
            "Last_Update",
            "Synopsis",
            "Character_Count",
            "Review_Count",
        ],
        result.novels,
    )
    spider.save_csv(
        args.output_dir / "characters.csv",
        ["Novel_Title", "Character_Name", "Gender", "Background"],
        result.characters,
    )
    spider.save_csv(
        args.output_dir / "reviews.csv",
        ["Novel_Title", "Review_Content", "Reviewer", "Review_Date"],
        result.reviews,
    )

    logger.info(
        "Scraping completed. Novels=%s, Characters=%s, Reviews=%s",
        len(result.novels),
        len(result.characters),
        len(result.reviews),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
