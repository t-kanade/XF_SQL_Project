"""Read Markdown files and extract deterministic hints."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from .html_tables import table_html_to_text
from .text_utils import (
    clean_text,
    infer_plan_id,
    infer_station_level,
    infer_unit_name,
    strip_inline_markdown,
)


def resolve_image_path(base_dir: Path, image_path: str) -> str:
    path = Path(image_path)
    if path.is_absolute():
        return str(path.resolve())
    return str((base_dir / path).resolve())


def extract_images(content: str, base_dir: Path) -> List[Dict[str, Any]]:
    images: List[Dict[str, Any]] = []
    current_title: Optional[str] = None
    markdown_image_re = re.compile(r"!\[[^\]]*]\(([^)]+)\)")
    html_image_re = re.compile(r"<img\b[^>]*\bsrc=[\"']([^\"']+)[\"'][^>]*>", re.IGNORECASE)
    html_strong_re = re.compile(r"<strong>(.*?)</strong>", re.IGNORECASE | re.DOTALL)

    for line in content.splitlines():
        line_title = current_title
        title_match = re.match(r"\s*\*\*(.+?)\*\*\s*$", line)
        if title_match:
            title = clean_text(strip_inline_markdown(title_match.group(1)))
            if title and title not in {"目 录", "目录"}:
                current_title = title
                line_title = title

        for strong_text in html_strong_re.findall(line):
            strong_title = clean_text(strong_text)
            if strong_title and not strong_title.lower().startswith("img "):
                line_title = strong_title

        for path in markdown_image_re.findall(line):
            source_path = clean_text(path)
            images.append(
                {
                    "image_no": len(images) + 1,
                    "image_name": line_title or f"图片{len(images) + 1}",
                    "source_path": resolve_image_path(base_dir, source_path) if source_path else None,
                    "remark": None,
                }
            )

        for path in html_image_re.findall(line):
            source_path = clean_text(path)
            images.append(
                {
                    "image_no": len(images) + 1,
                    "image_name": line_title or f"图片{len(images) + 1}",
                    "source_path": resolve_image_path(base_dir, source_path) if source_path else None,
                    "remark": None,
                }
            )

        if line_title:
            current_title = line_title

    return images


def extract_markdown_snippets(content: str) -> Dict[str, str]:
    table_matches = list(re.finditer(r"<table\b.*?</table>", content, flags=re.IGNORECASE | re.DOTALL))
    if not table_matches:
        return {
            "plan_unit": content,
            "facilities": content,
            "key": content,
            "decision": content,
            "force": content,
        }

    header = clean_text(strip_inline_markdown(content[: table_matches[0].start()])) or ""
    first_table = table_html_to_text(table_matches[0].group(0))
    rest = content[table_matches[0].end() :]
    later_tables = "\n\n".join(table_html_to_text(match.group(0)) for match in table_matches[1:])
    auxiliary = later_tables or rest or content

    force_index = auxiliary.find("初战力量编成")
    if force_index == -1:
        force_index = auxiliary.find("增援力量编成")
    if force_index == -1:
        decision = auxiliary
        force = auxiliary
    else:
        decision = auxiliary[:force_index]
        force = auxiliary[force_index:]

    basic = f"{header}\n\n{first_table}".strip()
    return {
        "plan_unit": basic,
        "facilities": basic,
        "key": basic,
        "decision": f"{header}\n\n{decision}".strip(),
        "force": f"{header}\n\n{force}".strip(),
    }


def parse_markdown_context(markdown_path: Path) -> Dict[str, Any]:
    content = markdown_path.read_text(encoding="utf-8")
    return {
        "source_markdown": str(markdown_path),
        "markdown_dir": str(markdown_path.parent),
        "markdown": content,
        "snippets": extract_markdown_snippets(content),
        "plan_id_hint": infer_plan_id(content),
        "unit_name_hint": infer_unit_name(content),
        "station_level_hint": infer_station_level(content),
        "images": extract_images(content, markdown_path.parent),
    }


def print_context(context: Mapping[str, Any]) -> None:
    preview = {
        "source_markdown": context["source_markdown"],
        "plan_id_hint": context["plan_id_hint"],
        "unit_name_hint": context["unit_name_hint"],
        "station_level_hint": context["station_level_hint"],
        "images": context["images"],
    }
    print(json.dumps(preview, ensure_ascii=False, indent=2))
