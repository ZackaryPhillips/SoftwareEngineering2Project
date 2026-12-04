"""Tests for reading a project folder. Run from the project folder:  python -m pytest tests"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "frontend"))
from project_folder import find_python_files, outline


def test_finds_only_the_projects_own_python_files(tmp_path):
    for name in ["main.py", "utils/math.py", "notes.txt", ".git/hook.py", "env/pyvenv.cfg", "env/lib.py"]:
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.write_text("")
    assert [p.relative_to(tmp_path).as_posix() for p in find_python_files(str(tmp_path))] == ["main.py", "utils/math.py"]


def test_outline_works_on_code_with_syntax_errors(tmp_path):
    path = tmp_path / "a.py"
    path.write_text("class Cart:\n    def total(self)\n        return 1\n")
    assert outline(path) == "Cart, total"
