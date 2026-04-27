"""HTML table parsing helpers for the fixed Markdown template."""

from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import List, Optional, Tuple

from .text_utils import clean_text


class TableTextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.rows: List[List[str]] = []
        self._current_row: Optional[List[str]] = None
        self._current_cell: Optional[List[str]] = None

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        tag = tag.lower()
        if tag == "tr":
            self._current_row = []
        elif tag in {"td", "th"}:
            self._current_cell = []
        elif tag == "br" and self._current_cell is not None:
            self._current_cell.append("\n")
        elif tag == "img" and self._current_cell is not None:
            src = dict(attrs).get("src")
            if src:
                self._current_cell.append(f"[image:{src}]")

    def handle_data(self, data: str) -> None:
        if self._current_cell is not None:
            self._current_cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in {"td", "th"} and self._current_cell is not None:
            cell = clean_text("".join(self._current_cell)) or ""
            if self._current_row is not None:
                self._current_row.append(cell)
            self._current_cell = None
        elif tag == "tr" and self._current_row is not None:
            if any(cell for cell in self._current_row):
                self.rows.append(self._current_row)
            self._current_row = None


def parse_html_table_rows(table_html: str) -> List[List[str]]:
    parser = TableTextParser()
    parser.feed(table_html)
    return parser.rows


def table_html_to_text(table_html: str) -> str:
    rows = parse_html_table_rows(table_html)
    lines = []
    for index, row in enumerate(rows, start=1):
        cells = [cell.replace("\n", " / ") for cell in row if cell]
        if cells:
            lines.append(f"row {index}: " + " | ".join(cells))
    return "\n".join(lines)


def extract_html_tables(content: str) -> List[str]:
    return re.findall(r"<table\b.*?</table>", content, flags=re.IGNORECASE | re.DOTALL)
