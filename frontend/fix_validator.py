"""Checks a suggested fix by running the same tests on the original code and the fixed code.

Everything runs on temporary copies, so the developer's own files are never changed.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

from api import relative_names

TIMEOUT = 60  # seconds for each of the two test runs; buggy code may loop forever

SUBPROCESS_OPTIONS = {
    "stdin": subprocess.DEVNULL,
    "creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0),
    # The packaged app's own Tk files would break tests that use tkinter.
    "env": {k: v for k, v in os.environ.items() if k not in ("TCL_LIBRARY", "TK_LIBRARY")},
}

# Runs pytest and records each result as it happens, so results survive a hang or a crash.
RUNNER = '''
import json, sys, pytest

out = open(sys.argv[1], "w", encoding="utf-8", buffering=1)

def record(**entry):
    out.write(json.dumps(entry) + "\\n")

class Recorder:
    def pytest_runtest_logstart(self, nodeid, location):
        record(test=nodeid, status="did not finish", message="")

    def pytest_runtest_logreport(self, report):
        if report.when == "call" or report.outcome != "passed":
            crash = getattr(report.longrepr, "reprcrash", None)
            record(test=report.nodeid, status=report.outcome, message=crash.message if crash else "")

    def pytest_collectreport(self, report):
        if report.failed:
            record(error=str(report.longrepr))

sys.path.extend(json.loads(sys.argv[2]))
sys.exit(pytest.main(sys.argv[3:], plugins=[Recorder()]))
'''


class ValidationError(Exception):
    """Raised when the fix can't be tested, with a message for the user."""


def validate_fix(source_paths: list, test_paths: list, fixes: list, timeout: float = TIMEOUT,
                 test_code: str = "") -> dict:
    """Run the tests before and after applying the fix. test_code is an extra test file that isn't saved anywhere.

    Returns {"verdict": "verified" | "not verified" | "inconclusive", "summary": str,
             "tests": [{"name", "before", "after", "message"}]}.
    """
    if not source_paths:
        raise ValidationError("This report has no attached files, so there is no code to test. "
                              "Attach the source files and submit the bug again.")
    python = _find_python()
    paths = list(dict.fromkeys([*source_paths, *test_paths]))
    names = dict(zip(paths, relative_names(paths)))
    files = {}
    for path, name in names.items():
        try:
            files[name] = Path(path).read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as e:
            raise ValidationError(f"Couldn't read {name}: {e}")

    # The fix may not touch the tests: both runs have to use the same ones.
    tests = [names[p] for p in test_paths]
    if test_code:
        tests.append("test_generated.py")
        files["test_generated.py"] = test_code
    sources = {name: text for name, text in files.items() if name not in tests}
    fixed = {**files, **apply_fix(sources, fixes)}

    before, before_error = _run_tests(python, files, sources, tests, timeout)
    after, after_error = _run_tests(python, fixed, sources, tests, timeout)
    if not before and not after:
        raise ValidationError(f"The tests couldn't run: {after_error or before_error or 'no tests were found.'}")

    missing = {"status": "did not run", "message": ""}
    results = []
    for test in dict.fromkeys([*before, *after]):
        old, new = before.get(test, missing), after.get(test, missing)
        if old["status"] == new["status"] == "skipped":
            continue
        message = new["message"] or (after_error if new is missing else "")
        results.append({"name": test, "before": old["status"], "after": new["status"],
                        "message": message.strip().split("\n")[0]})
    verdict, summary = _judge(results)
    return {"verdict": verdict, "summary": summary, "tests": results}


def _judge(results: list) -> tuple:
    def count(was_passing, now_passing):
        return sum((r["before"] == "passed") == was_passing and (r["after"] == "passed") == now_passing
                   for r in results)

    fixed, failing = count(False, True), count(False, False)
    broken, kept = count(True, False), count(True, True)
    parts = [f"{n} {label}" for n, label in [(fixed, "fixed"), (failing, "still failing"),
                                             (broken, "newly broken"), (kept, "still passing")] if n]
    summary = "Tests: " + (", ".join(parts) or "all skipped")
    if failing or broken:
        return "not verified", summary
    return ("verified" if fixed else "inconclusive"), summary


# ---------------- applying the fix ----------------

def apply_fix(files: dict, fixes: list) -> dict:
    """Return a copy of files ({name: text}) with each {file, original, replacement} applied."""
    if not fixes:
        raise ValidationError("There is no suggested fix to test.")
    files = dict(files)
    for fix in fixes:
        original = _trim_blank_lines(fix.get("original", ""))
        if not original:
            raise ValidationError("The fix doesn't say which code to replace, so it can't be tested.")

        # The AI sometimes gets the file name wrong, so fall back to looking in every file.
        wanted = fix.get("file", "").replace("\\", "/")
        named = [n for n in files if n == wanted] or \
                [n for n in files if PurePosixPath(n).name == PurePosixPath(wanted).name]
        matches = _find(files, named, original) or _find(files, list(files), original)
        if not matches:
            raise ValidationError(f"The code to replace wasn't found in the attached files ({wanted or 'no file named'}).")
        if len(matches) > 1:
            raise ValidationError(f"The code to replace appears more than once in {matches[0][0]}, "
                                  "so it isn't clear which one to change.")

        name, start = matches[0]
        lines = files[name].split("\n")
        end = start + len(original)
        lines[start:end] = _reindent(_trim_blank_lines(fix.get("replacement", "")), original, lines[start:end])
        files[name] = "\n".join(lines)
    return files


def _trim_blank_lines(code: str) -> list:
    lines = code.replace("\r\n", "\n").split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def _find(files: dict, names: list, original: list) -> list:
    """Find where the original lines appear, ignoring indentation unless it's needed to tell matches apart."""
    loose, exact = [], []
    for name in names:
        lines = files[name].split("\n")
        for i in range(len(lines) - len(original) + 1):
            window = lines[i:i + len(original)]
            if [l.strip() for l in window] == [l.strip() for l in original]:
                loose.append((name, i))
                if [l.rstrip() for l in window] == [l.rstrip() for l in original]:
                    exact.append((name, i))
    return exact or loose


def _indent(line: str) -> str:
    return line[:len(line) - len(line.lstrip())]


def _reindent(replacement: list, original: list, actual: list) -> list:
    """Restore indentation the AI left out, judging by how its "original" differs from the real code."""
    old, new = _indent(original[0]), _indent(actual[0])
    if old == new:
        return replacement
    # Often only the first line lost its indentation.
    only_first = len(original) > 1 and all(_indent(o) == _indent(a) for o, a in zip(original[1:], actual[1:]) if o.strip())
    return [new + line[len(old):] if line.strip() and line.startswith(old) and (i == 0 or not only_first) else line
            for i, line in enumerate(replacement)]


# ---------------- running the tests ----------------

def _find_python() -> str:
    """Find a Python that has pytest. The packaged app can't run tests itself, so it uses the user's Python."""
    packaged = getattr(sys, "frozen", False)
    for python in [shutil.which("python"), shutil.which("py")] if packaged else [sys.executable]:
        if python and subprocess.run([python, "-c", "import pytest"], **SUBPROCESS_OPTIONS,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
            return python
    raise ValidationError("Testing a fix needs Python with pytest. "
                          "Install Python, then run: python -m pip install pytest")


def _run_tests(python: str, files: dict, sources: dict, tests: list, timeout: float) -> tuple:
    """Run the tests on a temporary copy. Returns ({test: {status, message}}, error that stopped tests loading)."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        code = Path(tmp, "code")
        for name, text in files.items():
            path = code / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

        # Let tests import the code from whichever folder the project treats as its root.
        folders = dict.fromkeys(str(code / parent) for name in sources for parent in PurePosixPath(name).parents)
        results, log = Path(tmp, "results.jsonl"), Path(tmp, "output.txt")
        command = [python, "-B", "-c", RUNNER, str(results), json.dumps(list(folders)),
                   "-q", "-p", "no:cacheprovider", "--continue-on-collection-errors", "--rootdir=.", *tests]
        with open(log, "w") as output:
            try:
                subprocess.run(command, cwd=code, stdout=output, stderr=subprocess.STDOUT,
                               timeout=timeout, **SUBPROCESS_OPTIONS)
            except subprocess.TimeoutExpired:
                pass    # the test that was running stays marked "did not finish"

        outcomes, error = {}, ""
        for line in results.read_text(encoding="utf-8").splitlines() if results.exists() else []:
            entry = json.loads(line)
            if "error" in entry:
                reasons = [l[1:].strip() for l in entry["error"].splitlines() if l.startswith("E ")]
                error = reasons[-1] if reasons else entry["error"].strip().split("\n")[-1]
            else:
                outcomes[entry["test"]] = {"status": entry["status"], "message": entry["message"]}
        return outcomes, error
