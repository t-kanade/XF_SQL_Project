from __future__ import annotations

import html as html_lib
import re


def normalize_text(text: str) -> str:
    return text.replace("\xa0", " ").replace("\u3000", " ")


def escape_markdown_text(text: str) -> str:
    text = normalize_text(text)
    return re.sub(r"([\\`*_{}\[\]()#+.!|<>])", r"\\\1", text)


def escape_html_text(text: str) -> str:
    return html_lib.escape(normalize_text(text), quote=False)


def escape_html_attr(text: str) -> str:
    return html_lib.escape(text, quote=True)


def collapse_blank_lines(markdown: str) -> str:
    markdown = merge_adjacent_markdown_emphasis(markdown)
    markdown = re.sub(r"[ \t]+\n", "\n", markdown)
    markdown = re.sub(r"\n{3,}", "\n\n", markdown)
    return markdown.strip() + "\n"


def merge_adjacent_markdown_emphasis(markdown: str) -> str:
    for _ in range(10):
        merged = re.sub(r"\*\*([^*\n]+)\*\*\*\*([^*\n]+)\*\*", r"**\1\2**", markdown)
        if merged == markdown:
            break
        markdown = merged
    return markdown

