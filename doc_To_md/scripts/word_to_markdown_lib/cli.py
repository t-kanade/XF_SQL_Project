from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .batch import convert_directory, convert_word_file
from .common import log


def resolve_path(repo_root: Path, value: str) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = (repo_root / path).resolve()
    return path


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(
        description=(
            "Convert .doc files under docFile/ into Markdown packages under output/. "
            "Each source file gets its own output folder with a Markdown file, converted DOCX, and pic/ assets."
        )
    )
    parser.add_argument(
        "input",
        nargs="?",
        help="Optional single .doc/.docx file to convert. If omitted, docFile/ is converted in batch.",
    )
    parser.add_argument(
        "--input-dir",
        default="docFile",
        help="Directory to scan when no single input file is provided. Defaults to docFile.",
    )
    parser.add_argument(
        "--output-root",
        default="output",
        help="Directory that receives per-document output folders. Defaults to output.",
    )
    parser.add_argument(
        "--include-docx",
        action="store_true",
        help="Also process .docx files when scanning a directory.",
    )
    args = parser.parse_args()

    output_root = resolve_path(repo_root, args.output_root)
    if args.input:
        input_path = resolve_path(repo_root, args.input)
        if not input_path.exists():
            raise SystemExit(f"Input file not found: {input_path}")
        result = convert_word_file(input_path, output_root)
        log(f"package written to {result.output_dir}")
        log(f"images extracted: {result.image_count}")
        return 0

    input_dir = resolve_path(repo_root, args.input_dir)
    results = convert_directory(input_dir, output_root, include_docx=args.include_docx)
    log(f"converted {len(results)} file(s)")
    return 0


def run_main() -> int:
    try:
        return main()
    except RuntimeError as exc:
        print(f"[word_to_markdown] error: {exc}", file=sys.stderr)
        return 1
