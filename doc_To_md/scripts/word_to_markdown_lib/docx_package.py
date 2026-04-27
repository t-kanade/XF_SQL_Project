from __future__ import annotations

import posixpath
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET


NS = {
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
}

DOCUMENT_PART = "word/document.xml"
IMAGE_REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"


@dataclass
class Relationship:
    rel_type: str
    target: str
    target_mode: str | None = None


def q(prefix: str, tag: str) -> str:
    return f"{{{NS[prefix]}}}{tag}"


def attr(prefix: str, name: str) -> str:
    return f"{{{NS[prefix]}}}{name}"


def val(element: ET.Element | None, default: str | None = None) -> str | None:
    if element is None:
        return default
    return element.get(attr("w", "val"), default)


def is_false_property(element: ET.Element | None) -> bool:
    value = val(element)
    return value in {"0", "false", "False", "off", "none"}


def validate_docx(docx_path: Path) -> None:
    try:
        with zipfile.ZipFile(docx_path) as zf:
            names = set(zf.namelist())
            if DOCUMENT_PART not in names:
                raise RuntimeError(f"DOCX package has no `{DOCUMENT_PART}`.")
            document_xml = zf.read(DOCUMENT_PART)
    except zipfile.BadZipFile as exc:
        raise RuntimeError(f"Not a valid DOCX zip package: {docx_path}") from exc

    if b"Root Entry" in document_xml and b"WordDocument" in document_xml:
        raise RuntimeError(
            "The converted DOCX appears to contain embedded legacy .doc binary data instead of normal Word XML."
        )

    try:
        root = ET.fromstring(document_xml)
    except ET.ParseError as exc:
        raise RuntimeError(f"DOCX document XML could not be parsed: {exc}") from exc

    if root.find("w:body", NS) is None:
        raise RuntimeError("DOCX document XML has no body.")


def relationship_part_for(source_part: str) -> str:
    directory = posixpath.dirname(source_part)
    filename = posixpath.basename(source_part)
    return posixpath.join(directory, "_rels", f"{filename}.rels")


def resolve_part_path(source_part: str, target: str) -> str:
    if target.startswith("/"):
        return target.lstrip("/")
    return posixpath.normpath(posixpath.join(posixpath.dirname(source_part), target))


def load_relationships(zf: zipfile.ZipFile, source_part: str) -> dict[str, Relationship]:
    rels_part = relationship_part_for(source_part)
    if rels_part not in zf.namelist():
        return {}

    root = ET.fromstring(zf.read(rels_part))
    relationships: dict[str, Relationship] = {}
    for rel in root.findall("rel:Relationship", NS):
        rel_id = rel.get("Id")
        rel_type = rel.get("Type")
        target = rel.get("Target")
        if not rel_id or not rel_type or not target:
            continue
        relationships[rel_id] = Relationship(
            rel_type=rel_type,
            target=target,
            target_mode=rel.get("TargetMode"),
        )
    return relationships

