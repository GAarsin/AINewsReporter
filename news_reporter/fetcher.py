from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from typing import Iterable

import feedparser
import requests

from news_reporter.config import DEFAULT_AI_RSS_FEEDS


@dataclass(frozen=True)
class NewsItem:
    title: str
    link: str
    source: str
    published: datetime | None
    summary: str


def _parse_published(entry: feedparser.FeedParserDict) -> datetime | None:
    for key in ("published_parsed", "updated_parsed"):
        t = entry.get(key)
        if t:
            try:
                return datetime(*t[:6], tzinfo=timezone.utc)
            except (TypeError, ValueError):
                pass
    for key in ("published", "updated"):
        raw = entry.get(key)
        if raw:
            try:
                dt = parsedate_to_datetime(raw)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt
            except (TypeError, ValueError):
                pass
    return None


def _strip_html(raw: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw)
    return " ".join(unescape(text).split())


def _clean_summary(entry: feedparser.FeedParserDict) -> str:
    raw = entry.get("summary") or entry.get("description") or ""
    if not raw:
        return ""
    text = _strip_html(raw)
    return text[:280] + ("…" if len(text) > 280 else "")


def fetch_feed(source: str, url: str, timeout: float = 25.0) -> list[NewsItem]:
    headers = {"User-Agent": "NewsReporter/1.0 (+local AI digest)"}
    try:
        resp = requests.get(url, headers=headers, timeout=timeout)
        resp.raise_for_status()
        parsed = feedparser.parse(resp.content)
    except (requests.RequestException, OSError):
        parsed = feedparser.parse(url)

    items: list[NewsItem] = []
    for entry in parsed.entries or []:
        link = (entry.get("link") or "").strip()
        title = (entry.get("title") or "").strip()
        if not link or not title:
            continue
        items.append(
            NewsItem(
                title=title,
                link=link,
                source=source,
                published=_parse_published(entry),
                summary=_clean_summary(entry),
            )
        )
    return items


def collect_news(
    feeds: Iterable[tuple[str, str]],
    max_per_feed: int,
    max_total: int,
) -> list[NewsItem]:
    seen_links: set[str] = set()
    collected: list[NewsItem] = []

    for source, url in feeds:
        batch = fetch_feed(source, url)
        batch.sort(key=lambda x: x.published or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
        count = 0
        for item in batch:
            if item.link in seen_links:
                continue
            seen_links.add(item.link)
            collected.append(item)
            count += 1
            if max_per_feed > 0 and count >= max_per_feed:
                break

    collected.sort(
        key=lambda x: x.published or datetime.min.replace(tzinfo=timezone.utc),
        reverse=True,
    )
    if max_total > 0:
        collected = collected[:max_total]
    return collected


def all_feeds(extra_urls: list[str]) -> list[tuple[str, str]]:
    feeds = list(DEFAULT_AI_RSS_FEEDS)
    for i, url in enumerate(extra_urls, start=1):
        feeds.append((f"自定义源 {i}", url))
    return feeds
