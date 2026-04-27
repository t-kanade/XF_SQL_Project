from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from .common import log
from .converter import DocxMarkdownConverter
from .docx_package import validate_docx
from .soffice import convert_legacy_doc_to_docx


WORD_EXTENSIONS = {".doc", ".docx"}


@dataclass
class ConversionResult:
    source: Path
    output_dir: Path
    markdown: Path
    docx: Path
    image_count: int


def discover_word_files(input_dir: Path, *, include_docx: bool = False) -> list[Path]:
    if not input_dir.exists():
        raise RuntimeError(f"Input directory not found: {input_dir}")
    if not input_dir.is_dir():
        raise RuntimeError(f"Input path is not a directory: {input_dir}")

    extensions = WORD_EXTENSIONS if include_docx else {".doc"}
    return sorted(
        path for path in input_dir.iterdir() if path.is_file() and path.suffix.lower() in extensions and not path.name.startswith("~$")
    )


def convert_word_file(input_path: Path, output_root: Path) -> ConversionResult:
    output_dir = output_root / input_path.stem
    output_dir.mkdir(parents=True, exist_ok=True)

    suffix = input_path.suffix.lower()
    if suffix == ".doc":
        converted_docx = convert_legacy_doc_to_docx(input_path, output_dir)
    elif suffix == ".docx":
        validate_docx(input_path)
        converted_docx = copy_docx_to_output(input_path, output_dir, input_path.stem)
    else:
        raise RuntimeError(f"Unsupported Word file type: {input_path}")

    working_docx = copy_docx_to_output(converted_docx, output_dir, input_path.stem)
    markdown = output_dir / f"{input_path.stem}.md"
    pic_dir = output_dir / "pic"
    DocxMarkdownConverter(working_docx, markdown, pic_dir).convert()

    return ConversionResult(
        source=input_path,
        output_dir=output_dir,
        markdown=markdown,
        docx=working_docx,
        image_count=len(list(pic_dir.glob("*"))) if pic_dir.exists() else 0,
    )


def convert_directory(input_dir: Path, output_root: Path, *, include_docx: bool = False) -> list[ConversionResult]:
    word_files = discover_word_files(input_dir, include_docx=include_docx)
    if not word_files:
        raise RuntimeError(f"No Word files found in {input_dir}")

    output_root.mkdir(parents=True, exist_ok=True)
    results: list[ConversionResult] = []
    for input_path in word_files:
        log(f"processing {input_path}")
        result = convert_word_file(input_path, output_root)
        results.append(result)
        log(f"markdown written to {result.markdown}")
    return results


def copy_docx_to_output(source_docx: Path, output_dir: Path, stem: str) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / f"{stem}.docx"
    if source_docx.resolve() != target.resolve():
        shutil.copy2(source_docx, target)
    return target
