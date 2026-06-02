import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _bool(s: str | None, default: bool) -> bool:
    if s is None or s.strip() == "":
        return default
    return s.strip().lower() in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class Settings:
    smtp_host: str
    smtp_port: int
    smtp_use_ssl: bool
    smtp_user: str
    smtp_password: str
    mail_from: str
    mail_to: str
    daily_hour: int
    daily_minute: int
    max_items_per_feed: int
    max_items_total: int
    extra_rss_urls: list[str]
    deepseek_enabled: bool
    deepseek_api_key: str
    deepseek_base_url: str
    deepseek_model: str
    deepseek_timeout: float


DEFAULT_AI_RSS_FEEDS: list[tuple[str, str]] = [
    ("MIT Technology Review · AI", "https://www.technologyreview.com/topic/artificial-intelligence/feed/"),
    ("The Verge · AI", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"),
    ("Hugging Face Blog", "https://huggingface.co/blog/feed.xml"),
    ("Google Research Blog", "https://research.google/blog/rss/"),
    ("OpenAI News", "https://openai.com/news/rss.xml"),
    ("Ars Technica · AI", "https://feeds.arstechnica.com/arstechnica/technology-lab"),
]


def load_settings() -> Settings:
    extra = os.getenv("EXTRA_RSS_URLS", "").strip()
    extra_urls = [u.strip() for u in extra.split(",") if u.strip()]
    return Settings(
        smtp_host=os.getenv("SMTP_HOST", "").strip(),
        smtp_port=int(os.getenv("SMTP_PORT", "465")),
        smtp_use_ssl=_bool(os.getenv("SMTP_USE_SSL"), True),
        smtp_user=os.getenv("SMTP_USER", "").strip(),
        smtp_password=os.getenv("SMTP_PASSWORD", "").strip(),
        mail_from=os.getenv("MAIL_FROM", "").strip(),
        mail_to=os.getenv("MAIL_TO", "").strip(),
        daily_hour=int(os.getenv("DAILY_HOUR", "8")),
        daily_minute=int(os.getenv("DAILY_MINUTE", "0")),
        max_items_per_feed=int(os.getenv("MAX_ITEMS_PER_FEED", "5")),
        max_items_total=int(os.getenv("MAX_ITEMS_TOTAL", "30")),
        extra_rss_urls=extra_urls,
        deepseek_enabled=_bool(os.getenv("DEEPSEEK_ENABLED"), True),
        deepseek_api_key=os.getenv("DEEPSEEK_API_KEY", "").strip(),
        deepseek_base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1").strip(),
        deepseek_model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat").strip(),
        deepseek_timeout=float(os.getenv("DEEPSEEK_TIMEOUT", "120")),
    )


def validate_mail_settings(s: Settings) -> list[str]:
    missing: list[str] = []
    if not s.smtp_host:
        missing.append("SMTP_HOST")
    if not s.smtp_user:
        missing.append("SMTP_USER")
    if not s.smtp_password:
        missing.append("SMTP_PASSWORD")
    if not s.mail_from:
        missing.append("MAIL_FROM")
    if not s.mail_to:
        missing.append("MAIL_TO")
    return missing
