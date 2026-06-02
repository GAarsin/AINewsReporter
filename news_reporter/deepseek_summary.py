from __future__ import annotations

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

from news_reporter.config import Settings
from news_reporter.fetcher import NewsItem

log = logging.getLogger("news_reporter")

SYSTEM_PROMPT = """你是一位 AI 行业分析师，负责为读者撰写「AI 早报」中的行业动态摘要。
要求：
- 使用简体中文，语气专业、清晰，避免夸张和未经证实的推断
- 仅基于用户提供的新闻列表归纳，不要编造未出现的事实
- 结构固定为 Markdown：
  ### 今日要点
  （3～5 条 bullet，每条一句话）
  ### 行业动态
  （按主题分 bullet：模型与能力、产品与商业、研究与应用、政策与生态等，只写有素材的主题）
  ### 值得跟进
  （1～3 条，指出后续可能值得观察的方向）
- 总篇幅约 400～700 字"""


def _format_items_for_prompt(items: list[NewsItem], tz_name: str) -> str:
    tz = ZoneInfo(tz_name)
    lines: list[str] = []
    for i, item in enumerate(items, start=1):
        when = "时间未知"
        if item.published:
            when = item.published.astimezone(tz).strftime("%Y-%m-%d %H:%M")
        block = f"{i}. [{item.source}] {item.title}\n   时间: {when}\n   链接: {item.link}"
        if item.summary:
            block += f"\n   摘要: {item.summary}"
        lines.append(block)
    return "\n\n".join(lines)


def summarize_industry_digest(
    items: list[NewsItem],
    settings: Settings,
    tz_name: str = "Asia/Shanghai",
) -> str | None:
    if not settings.deepseek_enabled:
        return None
    if not settings.deepseek_api_key:
        log.warning("已开启 DeepSeek 摘要但未配置 DEEPSEEK_API_KEY，跳过")
        return None
    if not items:
        return None

    today = datetime.now(ZoneInfo(tz_name)).strftime("%Y-%m-%d")
    user_content = (
        f"日期：{today}\n"
        f"共 {len(items)} 条新闻，请据此撰写行业动态摘要：\n\n"
        f"{_format_items_for_prompt(items, tz_name)}"
    )

    url = settings.deepseek_base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": settings.deepseek_model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        "temperature": 0.4,
        "max_tokens": 2000,
    }
    headers = {
        "Authorization": f"Bearer {settings.deepseek_api_key}",
        "Content-Type": "application/json",
    }

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=settings.deepseek_timeout)
        resp.raise_for_status()
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        text = (content or "").strip()
        if not text:
            log.warning("DeepSeek 返回空内容")
            return None
        log.info("DeepSeek 行业摘要已生成（约 %d 字）", len(text))
        return text
    except (requests.RequestException, KeyError, IndexError, TypeError) as e:
        log.exception("DeepSeek 摘要失败: %s", e)
        return None
