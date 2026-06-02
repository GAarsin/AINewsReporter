from __future__ import annotations

import re
from html import escape


def markdown_to_email_html(md: str) -> str:
    """将有限 Markdown（### 标题、- 列表、段落）转为邮件 HTML。"""
    lines = md.replace("\r\n", "\n").split("\n")
    parts: list[str] = []
    in_list = False

    def close_list() -> None:
        nonlocal in_list
        if in_list:
            parts.append("</ul>")
            in_list = False

    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            close_list()
            continue
        if line.startswith("### "):
            close_list()
            parts.append(f"<h3 style='margin:20px 0 8px;font-size:16px;'>{escape(line[4:].strip())}</h3>")
            continue
        if line.startswith("## "):
            close_list()
            parts.append(f"<h3 style='margin:20px 0 8px;font-size:17px;'>{escape(line[3:].strip())}</h3>")
            continue
        m = re.match(r"^[-*]\s+(.+)$", line)
        if m:
            if not in_list:
                parts.append("<ul style='margin:8px 0;padding-left:22px;'>")
                in_list = True
            parts.append(f"<li style='margin:4px 0;'>{_inline_md(m.group(1))}</li>")
            continue
        close_list()
        parts.append(f"<p style='margin:8px 0;'>{_inline_md(line)}</p>")

    close_list()
    return "".join(parts)


def markdown_to_plain(md: str) -> str:
    text = md.replace("\r\n", "\n")
    text = re.sub(r"^###?\s+", "", text, flags=re.MULTILINE)
    return text.strip()

def _inline_md(text: str) -> str:
    s = escape(text)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    return s
