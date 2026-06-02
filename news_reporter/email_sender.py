from __future__ import annotations

import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from html import escape
from zoneinfo import ZoneInfo

from news_reporter.config import Settings
from news_reporter.fetcher import NewsItem
from news_reporter.markdown_util import markdown_to_email_html, markdown_to_plain


def _format_date(dt: datetime | None, tz: ZoneInfo) -> str:
    if dt is None:
        return "时间未知"
    return dt.astimezone(tz).strftime("%Y-%m-%d %H:%M")


def build_digest(
    items: list[NewsItem],
    tz_name: str = "Asia/Shanghai",
    industry_summary: str | None = None,
) -> tuple[str, str, str]:
    tz = ZoneInfo(tz_name)
    today = datetime.now(tz).strftime("%Y-%m-%d")
    subject = f"AI 早报 · {today}（{len(items)} 条）"

    if not items:
        plain = f"AI 早报 · {today}\n\n今日未能从 RSS 源拉取到条目，请检查网络或稍后再试。"
        html = f"""<!DOCTYPE html>
<html lang="zh-CN"><body>
<h2>AI 早报 · {today}</h2>
<p>今日未能从 RSS 源拉取到条目，请检查网络或稍后再试。</p>
</body></html>"""
        return subject, plain, html

    lines: list[str] = [f"AI 早报 · {today}", ""]
    summary_html = ""
    if industry_summary:
        lines.append("【行业动态摘要】")
        lines.append(markdown_to_plain(industry_summary))
        lines.append("")
        summary_html = (
            "<section style='margin-bottom:24px;padding:16px;background:#f6f8fa;"
            "border-radius:8px;border-left:4px solid #0969da;'>"
            "<h3 style='margin:0 0 12px;font-size:16px;'>行业动态摘要</h3>"
            f"{markdown_to_email_html(industry_summary)}"
            "</section>"
        )

    blocks: list[str] = []

    for i, item in enumerate(items, start=1):
        when = _format_date(item.published, tz)
        title = escape(item.title)
        link = escape(item.link, quote=True)
        source = escape(item.source)
        summary_text = escape(item.summary) if item.summary else ""

        lines.append(f"{i}. [{item.source}] {item.title}")
        lines.append(f"   {when} · {item.link}")
        if item.summary:
            lines.append(f"   {item.summary}")
        lines.append("")

        summary = (
            f"<p style='margin:6px 0 0;color:#555;'>{summary_text}</p>" if summary_text else ""
        )
        blocks.append(
            f"""<li style="margin-bottom:16px;">
<strong>{i}. {title}</strong><br/>
<span style="color:#666;font-size:13px;">{source} · {when}</span>
{summary}
<br/><a href="{link}">{link}</a>
</li>"""
        )

    plain = "\n".join(lines)
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="utf-8"/></head>
<body style="font-family:Segoe UI,PingFang SC,sans-serif;line-height:1.5;max-width:720px;margin:24px auto;">
<h2 style="border-bottom:1px solid #eee;padding-bottom:8px;">AI 早报 · {today}</h2>
{summary_html}
<h3 style="margin:24px 0 12px;font-size:16px;">新闻列表</h3>
<ol>{"".join(blocks)}</ol>
<p style="margin-top:32px;font-size:12px;color:#999;">由本地 News Reporter 自动发送</p>
</body></html>"""
    return subject, plain, html


def send_digest(
    settings: Settings,
    items: list[NewsItem],
    tz_name: str = "Asia/Shanghai",
    industry_summary: str | None = None,
) -> None:
    subject, plain, html = build_digest(items, tz_name=tz_name, industry_summary=industry_summary)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.mail_from
    msg["To"] = settings.mail_to
    msg.attach(MIMEText(plain, "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))

    timeout = 30
    if settings.smtp_use_ssl:
        with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=timeout) as server:
            server.login(settings.smtp_user, settings.smtp_password)
            server.sendmail(settings.mail_from, [settings.mail_to], msg.as_string())
    else:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=timeout) as server:
            server.starttls()
            server.login(settings.smtp_user, settings.smtp_password)
            server.sendmail(settings.mail_from, [settings.mail_to], msg.as_string())
