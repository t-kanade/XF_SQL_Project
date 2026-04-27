from __future__ import annotations

import subprocess


def log(message: str) -> None:
    print(f"[word_to_markdown] {message}")


def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, text=True, capture_output=True, check=False)

