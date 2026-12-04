"""Finds and outlines the Python files in a project folder, so the AI can choose the relevant ones."""
import os
import re
from pathlib import Path

SKIPPED_FOLDERS = {"__pycache__", "node_modules", "site-packages", "build", "dist"}


def find_python_files(folder: str) -> list[Path]:
    found = []
    for current, folders, names in os.walk(folder):
        # Leave out hidden folders, installed packages and virtual environments.
        folders[:] = sorted(f for f in folders if not f.startswith(".") and f not in SKIPPED_FOLDERS
                            and not Path(current, f, "pyvenv.cfg").exists())
        found += [Path(current, name) for name in sorted(names) if name.endswith(".py")]
    return found


def outline(path: Path) -> str:
    """List a file's classes and functions. Uses a text search, since buggy code may not parse."""
    code = path.read_text(encoding="utf-8", errors="replace")
    return ", ".join(re.findall(r"^\s*(?:async )?(?:def|class) (\w+)", code, re.MULTILINE))
