from __future__ import annotations

import os
import platform
import shutil
import tempfile
from pathlib import Path

from .common import log, run
from .docx_package import validate_docx


def which_any(names: list[str]) -> Path | None:
    for name in names:
        found = shutil.which(name)
        if found:
            return Path(found).resolve()
    return None


def find_soffice() -> Path | None:
    found = which_any(["soffice", "libreoffice"])
    if found:
        return found

    candidates: list[Path] = []
    system = platform.system()
    if system == "Darwin":
        candidates.extend(
            [
                Path("/Applications/LibreOffice.app/Contents/MacOS/soffice"),
                Path.home() / "Applications/LibreOffice.app/Contents/MacOS/soffice",
            ]
        )
    elif system == "Windows":
        program_files = [
            os.environ.get("ProgramFiles"),
            os.environ.get("ProgramFiles(x86)"),
            os.environ.get("ProgramW6432"),
        ]
        for base in filter(None, program_files):
            candidates.extend(
                [
                    Path(base) / "LibreOffice/program/soffice.exe",
                    Path(base) / "LibreOffice/program/soffice.com",
                ]
            )
    else:
        candidates.extend(
            [
                Path("/usr/bin/soffice"),
                Path("/usr/local/bin/soffice"),
                Path("/snap/bin/libreoffice"),
            ]
        )

    for candidate in candidates:
        if candidate.exists():
            return candidate.resolve()
    return None


def convert_legacy_doc_to_docx(input_doc: Path, output_dir: Path) -> Path:
    soffice = find_soffice()
    if not soffice:
        raise RuntimeError(
            "Legacy `.doc` input requires LibreOffice. Install LibreOffice and ensure `soffice` is available on PATH."
        )
    log(f"converting legacy .doc to .docx with LibreOffice at {soffice}")
    docx_path = convert_with_soffice(soffice, input_doc, output_dir)
    validate_docx(docx_path)
    return docx_path


def convert_with_soffice(soffice: Path, input_path: Path, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="lo_profile_") as profile:
        result = run(
            [
                str(soffice),
                f"-env:UserInstallation=file://{profile}",
                "--headless",
                "--convert-to",
                "docx:Office Open XML Text",
                "--outdir",
                str(output_dir),
                str(input_path),
            ]
        )
    if result.returncode != 0:
        raise RuntimeError(f"LibreOffice conversion failed:\n{result.stderr.strip() or result.stdout.strip()}")

    expected = output_dir / f"{input_path.stem}.docx"
    if expected.exists():
        return expected.resolve()

    matches = sorted(output_dir.glob(f"{input_path.stem}*.docx"), key=lambda path: path.stat().st_mtime, reverse=True)
    if matches:
        return matches[0].resolve()
    raise RuntimeError("LibreOffice reported success but did not create a `.docx` output.")
