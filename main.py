#!/usr/bin/env python3
"""本地 AI 新闻早报：拉取 RSS 并发送邮件。"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from zoneinfo import ZoneInfo

from news_reporter.config import load_settings, validate_mail_settings
from news_reporter.daemon_lock import DaemonLock
from news_reporter.deepseek_summary import summarize_industry_digest
from news_reporter.email_sender import send_digest
from news_reporter.fetcher import all_feeds, collect_news
from news_reporter.process_name import apply_process_identity

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("news_reporter")

TZ = ZoneInfo("Asia/Shanghai")


def run_once() -> int:
    settings = load_settings()
    missing = validate_mail_settings(settings)
    if missing:
        log.error("请在 .env 中配置: %s", ", ".join(missing))
        return 1

    feeds = all_feeds(settings.extra_rss_urls)
    log.info("正在从 %d 个 RSS 源收集新闻…", len(feeds))
    items = collect_news(
        feeds,
        max_per_feed=settings.max_items_per_feed,
        max_total=settings.max_items_total,
    )
    industry_summary: str | None = None
    if settings.deepseek_enabled and items:
        log.info("正在使用 DeepSeek 生成行业动态摘要…")
        industry_summary = summarize_industry_digest(items, settings, tz_name=str(TZ))
        if industry_summary is None:
            log.warning("未生成 DeepSeek 摘要，邮件将仅包含新闻列表")

    log.info("共 %d 条，正在发送邮件至 %s", len(items), settings.mail_to)

    try:
        send_digest(settings, items, tz_name=str(TZ), industry_summary=industry_summary)
    except OSError as e:
        log.exception("发送邮件失败: %s", e)
        return 1

    log.info("发送完成")
    return 0


def run_daemon() -> int:
    settings = load_settings()
    missing = validate_mail_settings(settings)
    if missing:
        log.error("请在 .env 中配置: %s", ", ".join(missing))
        return 1

    lock = DaemonLock()
    ok, lock_msg = lock.acquire()
    if not ok:
        log.error(lock_msg)
        return 1

    scheduler = BlockingScheduler(timezone=TZ)

    def job() -> None:
        log.info("定时任务开始")
        code = run_once()
        if code != 0:
            log.warning("本次任务未成功完成 (exit=%s)", code)

    trigger = CronTrigger(
        hour=settings.daily_hour,
        minute=settings.daily_minute,
        timezone=TZ,
    )
    scheduler.add_job(job, trigger, id="daily_ai_digest", replace_existing=True)
    next_run = trigger.get_next_fire_time(None, datetime.now(TZ))
    log.info(
        "守护进程已启动，每天 %02d:%02d (%s) 发送；下次运行: %s",
        settings.daily_hour,
        settings.daily_minute,
        TZ,
        next_run,
    )
    log.info("按 Ctrl+C 退出")

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        log.info("已停止")
    finally:
        lock.release()
    return 0


def main(argv: list[str] | None = None) -> int:
    apply_process_identity()

    parser = argparse.ArgumentParser(description="AI 新闻早报（RSS → 邮箱）")
    parser.add_argument(
        "--once",
        action="store_true",
        help="立即执行一次并退出（适合 Windows 任务计划程序）",
    )
    parser.add_argument(
        "--daemon",
        action="store_true",
        help="常驻进程，按 .env 中的 DAILY_HOUR/MINUTE 每天发送",
    )
    args = parser.parse_args(argv)

    if args.once:
        return run_once()
    if args.daemon:
        return run_daemon()

    parser.print_help()
    print("\n请使用 --once 或 --daemon", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
