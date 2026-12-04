"""Sends every bug in evaluation/bugs to the running backend, tests each suggested fix, and saves the results.

Usage:  python evaluation/run_evaluation.py [backend address]
"""
import sys
import time
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "frontend"))

import requests

import api
from fix_validator import ValidationError, validate_fix
from lib.model import Bug_Report

OUTCOMES = {"verified": "Fixed", "not verified": "Not fixed", "inconclusive": "Inconclusive"}


def evaluate(folder: Path) -> dict:
    """Report one bug the way a user would, then test the AI's fix with tests the AI hasn't seen."""
    def read(name):
        path = folder / name
        return path.read_text(encoding="utf-8").strip() if path.exists() else ""

    sources = [p.as_posix() for p in sorted(folder.glob("*.py"))]
    tests = [p.as_posix() for p in sorted(folder.glob("tests/*.py"))]
    bug = Bug_Report(read("description.txt"), read("error.txt"), sources)
    result = {"name": folder.name, "description": bug.get_bug_description(), "answer": "", "confidence": "-"}
    start = time.time()
    try:
        response = api.get_AI_response(api.post_bug(bug))
        bug.set_diagnosis(response["diagnosis"])
        result.update(answer=response["answer"], confidence=response["diagnosis"].get("confidence", "-"))
    except Exception as e:
        return {**result, "seconds": time.time() - start, "outcome": "No diagnosis", "detail": str(e)}
    result["seconds"] = time.time() - start
    try:
        tested = validate_fix(sources, tests, bug.get_proposed_fix(), timeout=15)
        return {**result, "outcome": OUTCOMES[tested["verdict"]], "detail": tested["summary"]}
    except ValidationError as e:
        return {**result, "outcome": "Could not be tested", "detail": str(e)}


def write_results(results: list, provider: str) -> Path:
    fixed = sum(r["outcome"] == "Fixed" for r in results)
    lines = [f"# Evaluation results: {provider}", "",
             f"Run on {date.today()}. **{fixed} of {len(results)} bugs fixed**, as shown by tests the AI did not see.", "",
             "| Bug | Result | Tests | AI's confidence | Time |", "|---|---|---|---|---|"]
    for r in results:
        detail = r["detail"].removeprefix("Tests: ").replace("|", "/").replace("\n", " ")
        lines.append(f"| {r['name']} | {r['outcome']} | {detail} | {r['confidence']} | {r['seconds']:.0f} s |")
    lines += ["", "## What the AI said"]
    for r in results:
        lines += ["", f"### {r['name']}", "", f"**Report:** {r['description']}", "",
                  "````", r["answer"].strip() or r["detail"], "````"]
    path = HERE / f"results_{provider}.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


if __name__ == "__main__":
    if len(sys.argv) > 1:
        api.API_BASE = sys.argv[1].rstrip("/")
    provider = requests.get(f"{api.API_BASE}/health", timeout=10).json()["provider"]
    results = []
    for folder in sorted(p for p in (HERE / "bugs").iterdir() if p.is_dir()):
        results.append(evaluate(folder))
        print(f"{folder.name}: {results[-1]['outcome']} ({results[-1]['detail']})", flush=True)
    print("Saved", write_results(results, provider))
