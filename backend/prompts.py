"""Builds the LLM prompt from a bug report and parses the LLM's reply into a diagnosis."""
import json
import re

from schemas import BugReport

INSTRUCTIONS = """You are a debugging assistant for Python programs.
Analyze the bug report below. Identify the most likely cause, where it is in the code,
and a minimal fix.

Reply with ONLY a JSON object (no markdown, no text before or after it) in this format:
{
  "summary": "one-sentence description of the defect",
  "explanation": "why the bug happens",
  "suspected_locations": [
    {"file": "path", "function": "name", "line": 0, "reason": "why this location is involved"}
  ],
  "proposed_fix": [
    {"file": "path", "original": "exact lines to replace", "replacement": "corrected lines"}
  ],
  "confidence": "low | medium | high"
}
"""

TEST_INSTRUCTIONS = """You are a debugging assistant for Python programs.
Analyze the bug report below. Provide a suggested test case for the bug report.

Reply with ONLY a JSON object (no markdown, no text before or after it) in this format:
{
  "summary": "a description of the proposed test case"
}
"""


SELECT_INSTRUCTIONS = """You are a debugging assistant for Python programs.
Below are a bug report and an outline of every file in the project. Choose the files you would
need to read to find and fix the bug, most relevant first. Choose only files that matter, and no more than {limit}.

Reply with ONLY a JSON object (no markdown, no text before or after it) in this format:
{{"files": ["path", "path"]}}
"""

TEST_CODE_INSTRUCTIONS = """You are a debugging assistant for Python programs.
Write a pytest file for the bug report below, based on the suggested test.
- At least one test must fail because of the bug and pass once it is fixed.
- At least one test must check related behavior that already works.
- Take the expected results from the bug description, not from what the buggy code does.
- Import the code under test. Do not copy it into the test file.

Reply with ONLY the Python code of the test file.
"""


def _report_parts(report: BugReport) -> list[str]:
    parts = ["## Bug description", report.description]

    if report.error_output.strip():
        parts += ["## Error output / stack trace", report.error_output]

    for f in report.files:
        # Line numbers help the model point at specific locations.
        numbered = "\n".join(f"{i:4d} | {line}"
                             for i, line in enumerate(f.content.splitlines(), start=1))
        parts += [f"## File: {f.path}", numbered]
    return parts


def build_prompt(report: BugReport) -> str:
    return "\n\n".join([INSTRUCTIONS, *_report_parts(report), "## Your JSON response"])


def build_selection_prompt(report: BugReport, limit: int) -> str:
    """Ask which files matter. The report's file contents are outlines, not full source code."""
    parts = [SELECT_INSTRUCTIONS.format(limit=limit), "## Bug description", report.description]
    if report.error_output.strip():
        parts += ["## Error output / stack trace", report.error_output]
    parts += ["## Project files", "\n".join(f"{f.path}: {f.content}" for f in report.files),
              "## Your JSON response"]
    return "\n\n".join(parts)


def parse_selection(raw: str, paths: list[str], limit: int) -> list[str]:
    """Extract the chosen files from the model's reply, ignoring any that don't exist."""
    chosen = (_extract_json(raw) or {}).get("files")
    return [p for p in dict.fromkeys(map(str, chosen)) if p in paths][:limit] if isinstance(chosen, list) else []


def parse_diagnosis(raw: str) -> dict:
    """Extract the JSON diagnosis from the model's reply.

    Models (especially the plain-text cmsai service) sometimes wrap JSON in markdown
    fences or add commentary, so we look for the outermost {...}. If that still fails,
    the raw text is returned as the explanation so the user sees something useful.
    """
    data = _extract_json(raw)
    if data is None:
        return {
            "summary": "",
            "explanation": raw.strip(),
            "suspected_locations": [],
            "proposed_fix": [],
            "confidence": "low",
            "parse_error": True,
        }

    fixes = _list_of_dicts(data.get("proposed_fix"))
    for fix in fixes:
        for key in ("original", "replacement"):
            fix[key] = _remove_line_numbers(str(fix.get(key) or ""))

    return {
        "summary": str(data.get("summary", "")),
        "explanation": str(data.get("explanation", "")),
        "suspected_locations": _list_of_dicts(data.get("suspected_locations")),
        "proposed_fix": fixes,
        "confidence": data.get("confidence") if data.get("confidence") in ("low", "medium", "high") else "low",
        "parse_error": False,
    }


def format_diagnosis(d: dict) -> str:
    """Plain-text rendering of a diagnosis, for clients that only display text."""
    if d.get("parse_error"):
        return d["explanation"] + "\n"

    lines = [f"Summary: {d['summary']}", f"Confidence: {d['confidence']}", "",
             "Explanation:", d["explanation"], ""]
    if d["suspected_locations"]:
        lines.append("Suspected locations:")
        for loc in d["suspected_locations"]:
            where = loc.get("file", "?")
            if loc.get("function"):
                where += f" in {loc['function']}()"
            if loc.get("line"):
                where += f", line {loc['line']}"
            lines.append(f"  - {where}: {loc.get('reason', '')}")
        lines.append("")
    for fix in d["proposed_fix"]:
        lines += [f"Proposed fix for {fix.get('file', '?')}:",
                  "--- original", fix.get("original", ""),
                  "+++ replacement", fix.get("replacement", ""), ""]
    return "\n".join(lines)


def _extract_json(raw: str) -> dict | None:
    text = re.sub(r"```(?:json)?", "", raw)
    start, end = text.find("{"), text.rfind("}")
    try:
        data = json.loads(text[start:end + 1]) if start != -1 and end > start else None
    except json.JSONDecodeError:
        data = None
    return data if isinstance(data, dict) else None


def parse_test_case(raw: str) -> str:
    """Extract the test case from the model's reply, or return the raw text if it isn't valid JSON."""
    data = _extract_json(raw) or {}
    return str(data.get("summary") or raw).strip()


def _remove_line_numbers(code: str) -> str:
    """Undo the "  12 | " numbering from build_prompt(), which models sometimes copy into their fix."""
    numbering = re.compile(r"\s*\d+ \|(?: |$)")
    lines = code.splitlines()
    if not all(numbering.match(line) for line in lines if line.strip()):
        return code
    return "\n".join(numbering.sub("", line, count=1) for line in lines)


def _list_of_dicts(value) -> list:
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


# sprint 4 - tim
def build_test_prompt(report: BugReport) -> str:
    return "\n\n".join([TEST_INSTRUCTIONS, *_report_parts(report), "## Your JSON response"])


def build_test_code_prompt(report: BugReport, suggestion: str) -> str:
    modules = [f"{f.path}: from {f.path[:-3].replace('/', '.')} import ..."
               for f in report.files if f.path.endswith(".py")]
    return "\n\n".join([TEST_CODE_INSTRUCTIONS, *_report_parts(report),
                        "## How to import each file", "\n".join(modules),
                        "## Suggested test", suggestion, "## Your Python code"])


def parse_test_code(raw: str) -> str:
    """Extract the code from the model's reply, which is often inside a markdown fence."""
    fenced = re.search(r"```[a-z]*\n(.*?)```", raw, re.DOTALL)
    return (fenced.group(1) if fenced else raw).strip() + "\n"
