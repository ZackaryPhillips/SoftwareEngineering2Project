"""Tests for reading the AI's reply. Run from the project folder:  python -m pytest tests"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "backend"))
from prompts import parse_diagnosis


@pytest.mark.parametrize("code, expected", [
    ("  10 |     low = middle", "    low = middle"),
    ("9 | def f():\n10 | \n11 |     return 1", "def f():\n\n    return 1"),
    ("    flags = 1 | 2\n    return flags", "    flags = 1 | 2\n    return flags"),
])
def test_copied_line_numbers_are_removed(code, expected):
    fix = {"file": "a.py", "original": code, "replacement": code}
    parsed = parse_diagnosis(json.dumps({"proposed_fix": [fix]}))["proposed_fix"][0]
    assert parsed == {"file": "a.py", "original": expected, "replacement": expected}
