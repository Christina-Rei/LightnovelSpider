"""Core spider implementation for scraping light novel data from BGM.tv."""

from __future__ import annotations

import csv
import logging
import random
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from requests import Response
from requests.exceptions import RequestException

import config


@dataclass
class ScrapeResult:
    novels: list[dict[str, str]]
    characters: list[dict[str, str]]
    reviews: list[dict[str, str]]


class LightNovelSpider:
    """Spider that scrapes light novel, character, and review data."""

    def __init__(self) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)
        self.session = requests.Session()

    def _sleep_with_rate_limit(self) -> None:
        delay = random.uniform(config.RATE_LIMIT_MIN_DELAY, config.RATE_LIMIT_MAX_DELAY)
        self.logger.debug("Rate limit sleep %.2fs", delay)
        time.sleep(delay)

    def _request_with_retry(self, url: str) -> Response | None:
        """Fetch URL with retries and exponential backoff."""
        for attempt in range(1, config.RETRY_TIMES + 1):
            headers = {
                "User-Agent": random.choice(config.USER_AGENTS),
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            }
            try:
                self._sleep_with_rate_limit()
                response = self.session.get(url, timeout=config.REQUEST_TIMEOUT, headers=headers)
                response.raise_for_status()
                return response
            except RequestException as exc:
                wait_time = (
                    (config.BACKOFF_BASE_SECONDS ** (attempt - 1))
                    + random.uniform(
                        config.BACKOFF_JITTER_MIN_SECONDS,
                        config.BACKOFF_JITTER_MAX_SECONDS,
                    )
                )
                self.logger.warning(
                    "Request failed (%s/%s): %s | %s",
                    attempt,
                    config.RETRY_TIMES,
                    url,
                    exc,
                )
                if attempt == config.RETRY_TIMES:
                    self.logger.error("Exceeded retry limit for URL: %s", url)
                    return None
                self.logger.info("Retrying in %.2f seconds", wait_time)
                time.sleep(wait_time)
        return None

    def _get_soup(self, url: str) -> BeautifulSoup | None:
        response = self._request_with_retry(url)
        if response is None:
            return None
        return BeautifulSoup(response.text, "lxml")

    @staticmethod
    def _clean_text(value: str | None) -> str:
        if not value:
            return ""
        return re.sub(r"\s+", " ", value).strip()

    def _extract_infobox(self, soup: BeautifulSoup) -> dict[str, str]:
        infobox = {}
        for item in soup.select("#infobox li"):
            raw = self._clean_text(item.get_text(" ", strip=True))
            if ":" in raw:
                key, val = raw.split(":", 1)
            elif "：" in raw:
                key, val = raw.split("：", 1)
            else:
                continue
            infobox[self._clean_text(key)] = self._clean_text(val)
        return infobox

    def _extract_novel_details(self, detail_url: str) -> dict[str, str]:
        soup = self._get_soup(detail_url)
        if soup is None:
            return {
                "Cover_URL": "",
                "Title": "",
                "Rating": "",
                "Author": "",
                "Series": "",
                "Status": "",
                "Last_Update": "",
                "Synopsis": "",
            }

        infobox = self._extract_infobox(soup)
        cover_node = soup.select_one("#bangumiInfo .infobox img")
        title_node = soup.select_one("h1.nameSingle a") or soup.select_one("h1 a")
        rating_node = soup.select_one(".global_score .number") or soup.select_one(".number")
        synopsis_node = soup.select_one("#subject_summary")

        author = infobox.get("作者") or infobox.get("原作") or infobox.get("漫画") or ""
        series = infobox.get("系列") or infobox.get("丛书") or infobox.get("所属") or ""
        status = (
            infobox.get("连载状态")
            or infobox.get("状态")
            or infobox.get("出版状态")
            or ""
        )
        last_update = infobox.get("发售日") or infobox.get("出版年") or infobox.get("连载开始") or ""

        return {
            "Cover_URL": (
                urljoin("https://bgm.tv", cover_node["src"].strip())
                if cover_node and cover_node.has_attr("src")
                else ""
            ),
            "Title": self._clean_text(title_node.get_text()) if title_node else "",
            "Rating": self._clean_text(rating_node.get_text()) if rating_node else "",
            "Author": author,
            "Series": series,
            "Status": status,
            "Last_Update": last_update,
            "Synopsis": self._clean_text(synopsis_node.get_text(" ", strip=True)) if synopsis_node else "",
        }

    @staticmethod
    def _subject_id(subject_url: str) -> str:
        match = re.search(r"/subject/(\d+)", subject_url)
        return match.group(1) if match else ""

    def _extract_characters(self, novel_title: str, subject_url: str) -> list[dict[str, str]]:
        subject_id = self._subject_id(subject_url)
        if not subject_id:
            return []

        characters_url = f"https://bgm.tv/subject/{subject_id}/characters"
        soup = self._get_soup(characters_url)
        if soup is None:
            return []

        records: list[dict[str, str]] = []
        for item in soup.select("#columnInSubjectA .browserFull li.item"):
            name_node = item.select_one("h3 a")
            text = self._clean_text(item.get_text(" ", strip=True))
            gender = ""
            if "女" in text and "男" not in text:
                gender = "女"
            elif "男" in text and "女" not in text:
                gender = "男"

            bg_node = item.select_one(".info") or item.select_one(".tip")
            records.append(
                {
                    "Novel_Title": novel_title,
                    "Character_Name": self._clean_text(name_node.get_text()) if name_node else "",
                    "Gender": gender,
                    "Background": self._clean_text(bg_node.get_text(" ", strip=True)) if bg_node else "",
                }
            )
        return records

    def _extract_reviews(
        self,
        novel_title: str,
        subject_url: str,
        max_reviews: int = config.MAX_REVIEWS_PER_NOVEL,
    ) -> list[dict[str, str]]:
        subject_id = self._subject_id(subject_url)
        if not subject_id:
            return []

        reviews_url = f"https://bgm.tv/subject/{subject_id}/reviews"
        soup = self._get_soup(reviews_url)
        if soup is None:
            return []

        records: list[dict[str, str]] = []
        for item in soup.select("#entry_list .item")[:max_reviews]:
            content_node = item.select_one(".content") or item.select_one(".message")
            reviewer_node = item.select_one(".tip_j a") or item.select_one(".tip a")
            date_node = item.select_one(".tip_j .time") or item.select_one(".time")
            records.append(
                {
                    "Novel_Title": novel_title,
                    "Review_Content": self._clean_text(content_node.get_text(" ", strip=True)) if content_node else "",
                    "Reviewer": self._clean_text(reviewer_node.get_text()) if reviewer_node else "",
                    "Review_Date": self._clean_text(date_node.get_text()) if date_node else "",
                }
            )
        return records

    def _extract_list_items(self, soup: BeautifulSoup) -> Iterable[str]:
        for node in soup.select("#browserItemList li.item h3 a.l"):
            href = node.get("href", "")
            full_url = urljoin("https://bgm.tv", href)
            if "/subject/" in full_url:
                yield full_url

    def scrape(self, max_pages: int = 1) -> ScrapeResult:
        novels: list[dict[str, str]] = []
        characters: list[dict[str, str]] = []
        reviews: list[dict[str, str]] = []

        for page in range(1, max_pages + 1):
            page_url = config.BASE_URL if page == 1 else f"{config.BASE_URL}?page={page}"
            self.logger.info("Scraping list page %s: %s", page, page_url)
            list_soup = self._get_soup(page_url)
            if list_soup is None:
                continue

            novel_urls = list(self._extract_list_items(list_soup))
            if not novel_urls:
                self.logger.info("No novels found on page %s, stopping pagination", page)
                break

            for novel_url in novel_urls:
                self.logger.info("Scraping novel: %s", novel_url)
                detail = self._extract_novel_details(novel_url)
                fallback_id = self._subject_id(novel_url) or Path(urlparse(novel_url).path).name
                title = detail.get("Title") or f"{config.TITLE_FALLBACK_PREFIX}{fallback_id}"
                detail["Title"] = self._clean_text(title)

                novel_characters = self._extract_characters(title, novel_url)
                novel_reviews = self._extract_reviews(
                    title,
                    novel_url,
                    max_reviews=config.MAX_REVIEWS_PER_NOVEL,
                )

                detail["Character_Count"] = str(len(novel_characters))
                detail["Review_Count"] = str(len(novel_reviews))

                novels.append(detail)
                characters.extend(novel_characters)
                reviews.extend(novel_reviews)

        return ScrapeResult(novels=novels, characters=characters, reviews=reviews)

    def save_csv(self, file_path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with file_path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=fieldnames,
                extrasaction="ignore",
                quoting=csv.QUOTE_ALL,
            )
            writer.writeheader()
            for row in rows:
                cleaned = {key: self._clean_text(row.get(key, "")) for key in fieldnames}
                writer.writerow(cleaned)
