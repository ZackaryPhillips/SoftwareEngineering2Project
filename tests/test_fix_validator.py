"""Tests for the fix validator. Run from the project folder:  python -m pytest tests"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "frontend"))
from fix_validator import ValidationError, apply_fix, validate_fix

BUGGY = "def average(numbers):\n    return sum(numbers) / (len(numbers) + 1)\n\n\ndef biggest(numbers):\n    return max(numbers)\n"
TESTS = ("from stats import average, biggest\n\n"
         "def test_average():\n    assert average([2, 4, 6]) == 4\n\n"
         "def test_biggest():\n    assert biggest([2, 6, 4]) == 6\n")
ORIGINAL = "    return sum(numbers) / (len(numbers) + 1)"
GOOD_FIX = {"file": "stats.py", "original": ORIGINAL, "replacement": "    return sum(numbers) / len(numbers)"}


def run(tmp_path, fix, source=BUGGY, tests=TESTS, source_name="stats.py", test_name="test_stats.py", **kwargs):
    paths = []
    for name, text in [(source_name, source), (test_name, tests)]:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        paths.append(path.as_posix())
    result = validate_fix(paths[:1], paths[1:], [fix], **kwargs)
    assert Path(paths[0]).read_text() == source, "the developer's file must not change"
    return result


def test_good_fix_is_verified(tmp_path):
    result = run(tmp_path, GOOD_FIX)
    assert result["verdict"] == "verified"
    assert result["summary"] == "Tests: 1 fixed, 1 still passing"


def test_fix_that_does_not_help_is_not_verified(tmp_path):
    result = run(tmp_path, {**GOOD_FIX, "replacement": "    return sum(numbers) / (len(numbers) + 2)"})
    assert result["verdict"] == "not verified"
    assert "1 still failing" in result["summary"]


def test_fix_that_breaks_another_test_is_not_verified(tmp_path):
    result = run(tmp_path, {**GOOD_FIX, "replacement": "    return sum(numbers) / len(numbers)\n\n\nmax = min"})
    assert result["verdict"] == "not verified"
    assert "1 newly broken" in result["summary"]


def test_tests_that_already_passed_prove_nothing(tmp_path):
    tests = "from stats import biggest\n\ndef test_biggest():\n    assert biggest([2, 6]) == 6\n"
    assert run(tmp_path, GOOD_FIX, tests=tests)["verdict"] == "inconclusive"


def test_infinite_loop_is_stopped_and_can_be_fixed(tmp_path):
    source = "def count(n):\n    while n > 0:\n        pass\n    return n\n"
    tests = "from stats import count\n\ndef test_zero():\n    assert count(0) == 0\n\ndef test_three():\n    assert count(3) == 0\n"
    result = run(tmp_path, {"file": "stats.py", "original": "        pass", "replacement": "        n -= 1"},
                 source=source, tests=tests, timeout=8)
    assert result["verdict"] == "verified"
    assert result["tests"][1]["before"] == "did not finish"


def test_syntax_error_can_be_fixed(tmp_path):
    source = BUGGY.replace("def average(numbers):", "def average(numbers)").replace(" + 1", "")
    result = run(tmp_path, {"file": "stats.py", "original": "def average(numbers)", "replacement": "def average(numbers):"},
                 source=source)
    assert result["verdict"] == "verified"


def test_source_and_tests_in_separate_folders(tmp_path):
    tests = TESTS.replace("from stats", "from tools.stats")
    result = run(tmp_path, GOOD_FIX, tests=tests, source_name="app/tools/stats.py", test_name="elsewhere/test_stats.py")
    assert result["verdict"] == "verified"


def test_missing_module_is_explained(tmp_path):
    with pytest.raises(ValidationError, match="No module named 'other'"):
        run(tmp_path, GOOD_FIX, tests="import other\n" + TESTS)


def test_fix_cannot_change_the_tests(tmp_path):
    with pytest.raises(ValidationError, match="wasn't found"):
        run(tmp_path, {"file": "test_stats.py", "original": "    assert average([2, 4, 6]) == 4", "replacement": "    pass"})


@pytest.mark.parametrize("original, replacement", [
    ("if a:\n    x()", "if b:\n    x()"),                  # whole block lost its indentation
    ("if a:\n            x()", "if b:\n            x()"),  # only the first line lost it
])
def test_lost_indentation_is_restored(original, replacement):
    files = {"m.py": "class C:\n    def f():\n        if a:\n            x()\n"}
    fixed = apply_fix(files, [{"file": "m.py", "original": original, "replacement": replacement}])
    assert fixed["m.py"] == "class C:\n    def f():\n        if b:\n            x()\n"


def test_ambiguous_fix_is_refused():
    with pytest.raises(ValidationError, match="more than once"):
        apply_fix({"m.py": "x = 1\ny = 2\nx = 1\n"}, [{"file": "m.py", "original": "x = 1", "replacement": "x = 2"}])
