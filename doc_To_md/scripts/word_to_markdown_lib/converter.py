from __future__ import annotations

import re
import shutil
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

from .docx_package import (
    DOCUMENT_PART,
    IMAGE_REL_TYPE,
    NS,
    Relationship,
    attr,
    is_false_property,
    load_relationships,
    q,
    resolve_part_path,
    val,
    validate_docx,
)
from .formatting import (
    collapse_blank_lines,
    escape_html_attr,
    escape_html_text,
    escape_markdown_text,
    normalize_text,
)


@dataclass
class NumberingLevel:
    num_fmt: str
    lvl_text: str
    start: int = 1


@dataclass
class TableCell:
    content: str
    colspan: int = 1
    rowspan: int = 1


class DocxMarkdownConverter:
    def __init__(self, source_docx: Path, output_md: Path, pic_dir: Path) -> None:
        self.source_docx = source_docx
        self.output_md = output_md
        self.pic_dir = pic_dir
        self.pic_dir_name = pic_dir.name
        self.relationships: dict[str, Relationship] = {}
        self.media_by_part: dict[str, str] = {}
        self.media_by_rid: dict[str, str] = {}
        self.numbering: dict[tuple[str, str], NumberingLevel] = {}
        self.number_counters: dict[str, list[int]] = {}

    def convert(self) -> None:
        validate_docx(self.source_docx)
        if self.pic_dir.exists():
            shutil.rmtree(self.pic_dir)
        self.pic_dir.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(self.source_docx) as zf:
            self.relationships = load_relationships(zf, DOCUMENT_PART)
            self.extract_media(zf)
            self.numbering = self.load_numbering(zf)
            root = ET.fromstring(zf.read(DOCUMENT_PART))

        body = root.find("w:body", NS)
        if body is None:
            raise RuntimeError("DOCX document XML has no body.")

        blocks: list[str] = []
        for child in body:
            if child.tag == q("w", "p"):
                paragraph = self.paragraph_to_markdown(child)
                if paragraph:
                    blocks.append(paragraph)
            elif child.tag == q("w", "tbl"):
                table = self.table_to_html(child)
                if table:
                    blocks.append(table)

        self.output_md.parent.mkdir(parents=True, exist_ok=True)
        self.output_md.write_text(collapse_blank_lines("\n\n".join(blocks)), encoding="utf-8")

    def extract_media(self, zf: zipfile.ZipFile) -> None:
        used: set[str] = set()
        for name in zf.namelist():
            if not name.startswith("word/media/") or name.endswith("/"):
                continue
            target_name = safe_media_name(name, used)
            (self.pic_dir / target_name).write_bytes(zf.read(name))
            self.media_by_part[name] = f"{self.pic_dir_name}/{target_name}"

        for rel_id, relationship in self.relationships.items():
            if relationship.rel_type != IMAGE_REL_TYPE or relationship.target_mode == "External":
                continue
            part = resolve_part_path(DOCUMENT_PART, relationship.target)
            if part in self.media_by_part:
                self.media_by_rid[rel_id] = self.media_by_part[part]

    def load_numbering(self, zf: zipfile.ZipFile) -> dict[tuple[str, str], NumberingLevel]:
        if "word/numbering.xml" not in zf.namelist():
            return {}

        root = ET.fromstring(zf.read("word/numbering.xml"))
        abstract_levels: dict[tuple[str, str], NumberingLevel] = {}
        for abstract in root.findall("w:abstractNum", NS):
            abstract_id = abstract.get(attr("w", "abstractNumId"))
            if abstract_id is None:
                continue
            for level in abstract.findall("w:lvl", NS):
                ilvl = level.get(attr("w", "ilvl"), "0")
                start_text = val(level.find("w:start", NS), "1")
                abstract_levels[(abstract_id, ilvl)] = NumberingLevel(
                    num_fmt=val(level.find("w:numFmt", NS), "decimal") or "decimal",
                    lvl_text=val(level.find("w:lvlText", NS), "") or "",
                    start=int(start_text or "1"),
                )

        levels: dict[tuple[str, str], NumberingLevel] = {}
        for num in root.findall("w:num", NS):
            num_id = num.get(attr("w", "numId"))
            abstract_id = val(num.find("w:abstractNumId", NS))
            if num_id is None or abstract_id is None:
                continue
            for (candidate_abstract_id, ilvl), level in abstract_levels.items():
                if candidate_abstract_id == abstract_id:
                    levels[(num_id, ilvl)] = level
        return levels

    def paragraph_number_prefix(self, paragraph: ET.Element, html_mode: bool = False) -> str:
        num_pr = paragraph.find("w:pPr/w:numPr", NS)
        if num_pr is None:
            return ""

        num_id = val(num_pr.find("w:numId", NS))
        ilvl_text = val(num_pr.find("w:ilvl", NS), "0") or "0"
        if num_id is None:
            return ""

        level = self.numbering.get((num_id, ilvl_text))
        if level is None or level.num_fmt == "none":
            return ""

        ilvl = int(ilvl_text)
        counters = self.number_counters.setdefault(num_id, [])
        while len(counters) <= ilvl:
            counters.append(0)
        counters[ilvl] = max(counters[ilvl] + 1, level.start)
        del counters[ilvl + 1 :]

        if level.num_fmt == "bullet":
            return "- " if not html_mode else "&#8226; "

        label = level.lvl_text or f"%{ilvl + 1}."
        for index, counter in enumerate(counters, start=1):
            label = label.replace(f"%{index}", str(counter))
        return f"{escape_html_text(label)} " if html_mode else f"{escape_markdown_text(label)} "

    def paragraph_heading_level(self, paragraph: ET.Element) -> int | None:
        style = val(paragraph.find("w:pPr/w:pStyle", NS), "") or ""
        match = re.search(r"(?:Heading|标题)\s*([1-6])", style, re.IGNORECASE)
        if match:
            return int(match.group(1))
        return None

    def paragraph_to_markdown(self, paragraph: ET.Element) -> str:
        content = self.render_inline(paragraph, mode="markdown").strip()
        if not content:
            return ""

        prefix = self.paragraph_number_prefix(paragraph)
        content = f"{prefix}{content}" if prefix else content

        heading_level = self.paragraph_heading_level(paragraph)
        if heading_level is not None:
            plain = self.render_inline(paragraph, mode="plain").strip()
            if plain:
                return f"{'#' * heading_level} {escape_markdown_text(plain)}"
        return content

    def paragraph_to_html(self, paragraph: ET.Element) -> str:
        content = self.render_inline(paragraph, mode="html").strip()
        if not content:
            return ""
        prefix = self.paragraph_number_prefix(paragraph, html_mode=True)
        return f"{prefix}{content}" if prefix else content

    def render_inline(self, element: ET.Element, *, mode: str) -> str:
        fragments: list[str] = []
        for child in element:
            tag = child.tag
            if tag == q("w", "r"):
                fragments.append(self.render_run(child, mode=mode))
            elif tag == q("w", "hyperlink"):
                fragments.append(self.render_hyperlink(child, mode=mode))
            elif tag == q("w", "t"):
                fragments.append(self.format_text(child.text or "", mode=mode))
            elif tag == q("w", "tab"):
                fragments.append("&emsp;" if mode == "html" else "    ")
            elif tag == q("w", "br"):
                fragments.append("<br>" if mode == "html" else "  \n")
            elif tag == q("w", "drawing") or tag == q("w", "pict"):
                fragments.append(self.render_image(child, mode=mode))
            elif tag == q("w", "noBreakHyphen") or tag == q("w", "softHyphen"):
                fragments.append("-")
            elif tag in {q("w", "pPr"), q("w", "rPr")}:
                continue
            else:
                fragments.append(self.render_inline(child, mode=mode))
        return "".join(fragments)

    def render_run(self, run: ET.Element, *, mode: str) -> str:
        content = self.render_inline(run, mode=mode)
        if mode == "plain" or not content:
            return content

        run_pr = run.find("w:rPr", NS)
        if run_pr is None:
            return content

        bold = run_pr.find("w:b", NS) is not None and not is_false_property(run_pr.find("w:b", NS))
        italic = run_pr.find("w:i", NS) is not None and not is_false_property(run_pr.find("w:i", NS))
        underline = run_pr.find("w:u", NS) is not None and not is_false_property(run_pr.find("w:u", NS))

        if mode == "html":
            if bold:
                content = f"<strong>{content}</strong>"
            if italic:
                content = f"<em>{content}</em>"
            if underline:
                content = f"<u>{content}</u>"
            return content

        if self.fragment_contains_markup(content):
            return content
        if bold:
            content = f"**{content}**"
        if italic:
            content = f"*{content}*"
        if underline:
            content = f"<u>{content}</u>"
        return content

    def render_hyperlink(self, hyperlink: ET.Element, *, mode: str) -> str:
        content = self.render_inline(hyperlink, mode=mode)
        rel_id = hyperlink.get(attr("r", "id"))
        if not rel_id or rel_id not in self.relationships:
            return content

        target = self.relationships[rel_id].target
        if mode == "html":
            return f'<a href="{escape_html_attr(target)}">{content}</a>'
        if mode == "plain":
            return content
        return f"[{content}]({target})"

    def render_image(self, element: ET.Element, *, mode: str) -> str:
        rel_ids: list[str] = []
        for node in element.iter():
            embed = node.get(attr("r", "embed"))
            link = node.get(attr("r", "link"))
            vml_id = node.get(attr("r", "id"))
            for rel_id in (embed, link, vml_id):
                if rel_id and rel_id not in rel_ids:
                    rel_ids.append(rel_id)

        fragments: list[str] = []
        for rel_id in rel_ids:
            media_path = self.media_by_rid.get(rel_id)
            if not media_path:
                continue
            if mode == "html":
                fragments.append(f'<img src="{escape_html_attr(media_path)}" alt="">')
            elif mode == "markdown":
                fragments.append(f"\n\n![image]({media_path})\n\n")
            else:
                fragments.append("[image]")
        return "".join(fragments)

    def format_text(self, text: str, *, mode: str) -> str:
        if mode == "html":
            return escape_html_text(text)
        if mode == "markdown":
            return escape_markdown_text(text)
        return normalize_text(text)

    def fragment_contains_markup(self, text: str) -> bool:
        return any(marker in text for marker in ("![", "<img", "\n", "<br", "<a "))

    def table_to_html(self, table: ET.Element) -> str:
        rows: list[list[TableCell]] = []
        active_vertical_merges: dict[int, TableCell] = {}

        for row in table.findall("w:tr", NS):
            rendered_row: list[TableCell] = []
            col_index = self.row_grid_before(row)

            for cell in row.findall("w:tc", NS):
                colspan = self.cell_colspan(cell)
                vmerge = self.cell_vmerge(cell)

                if vmerge == "continue":
                    origin = active_vertical_merges.get(col_index)
                    if origin is not None:
                        origin.rowspan += 1
                    col_index += colspan
                    continue

                for col in range(col_index, col_index + colspan):
                    active_vertical_merges.pop(col, None)

                rendered_cell = TableCell(content=self.cell_to_html(cell), colspan=colspan)
                rendered_row.append(rendered_cell)

                if vmerge == "restart":
                    for col in range(col_index, col_index + colspan):
                        active_vertical_merges[col] = rendered_cell
                col_index += colspan

            rows.append(rendered_row)

        if not rows:
            return ""

        lines = ["<table>"]
        for row in rows:
            lines.append("  <tr>")
            if not row:
                lines.append("    <td></td>")
            for cell in row:
                attrs = []
                if cell.colspan > 1:
                    attrs.append(f'colspan="{cell.colspan}"')
                if cell.rowspan > 1:
                    attrs.append(f'rowspan="{cell.rowspan}"')
                attr_text = " " + " ".join(attrs) if attrs else ""
                lines.append(f"    <td{attr_text}>{cell.content}</td>")
            lines.append("  </tr>")
        lines.append("</table>")
        return "\n".join(lines)

    def cell_to_html(self, cell: ET.Element) -> str:
        parts: list[str] = []
        for child in cell:
            if child.tag == q("w", "p"):
                paragraph = self.paragraph_to_html(child)
                if paragraph:
                    parts.append(paragraph)
            elif child.tag == q("w", "tbl"):
                table = self.table_to_html(child)
                if table:
                    parts.append(table)
        return "<br>".join(parts)

    def row_grid_before(self, row: ET.Element) -> int:
        grid_before = row.find("w:trPr/w:gridBefore", NS)
        value = val(grid_before)
        return int(value) if value and value.isdigit() else 0

    def cell_colspan(self, cell: ET.Element) -> int:
        grid_span = cell.find("w:tcPr/w:gridSpan", NS)
        value = val(grid_span, "1") or "1"
        return int(value) if value.isdigit() else 1

    def cell_vmerge(self, cell: ET.Element) -> str | None:
        vmerge = cell.find("w:tcPr/w:vMerge", NS)
        if vmerge is None:
            return None
        return val(vmerge, "continue") or "continue"


def safe_media_name(name: str, used: set[str]) -> str:
    basename = Path(name).name
    stem = Path(basename).stem or "image"
    suffix = Path(basename).suffix
    candidate = f"{stem}{suffix}"
    counter = 2
    while candidate in used:
        candidate = f"{stem}_{counter}{suffix}"
        counter += 1
    used.add(candidate)
    return candidate
