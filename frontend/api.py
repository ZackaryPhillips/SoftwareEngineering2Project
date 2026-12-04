import os
import time
import requests

from project_folder import find_python_files, outline

API_BASE = os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")  # set BACKEND_URL if the backend is on another computer

def relative_names(paths: list) -> list:
    """Name each file relative to the files' shared folder, e.g. "utils/math.py".

    This is what the AI sees (and what the GUI lists), so local folder names aren't sent.
    """
    if not paths:
        return []
    try:
        base = os.path.dirname(paths[0]) if len(paths) == 1 else os.path.commonpath(paths)
    except ValueError:  # files on different drives share no folder
        base = None
    names = [os.path.relpath(p, base) if base else os.path.basename(p) for p in paths]
    return [n.replace("\\", "/") for n in names]

def _read_files(paths: list) -> list:
    """Load attached files as [{path, content}] for the backend."""
    files = []
    for path, name in zip(paths, relative_names(paths)):
        try:
            with open(path, encoding="utf-8") as f:
                content = f.read()
        except UnicodeDecodeError:
            raise ValueError(f"{os.path.basename(path)} is not a text file.")
        files.append({"path": name, "content": content})
    return files

def _raise_for_status(resp):
    """Like resp.raise_for_status(), but uses the backend's error message when there is one."""
    if resp.ok:
        return
    try:
        message = resp.json()["error"]
    except (ValueError, KeyError, TypeError):
        resp.raise_for_status()
    else:
        raise RuntimeError(message)

def get_ai_status() -> str:
    """Which AI would answer now: "remote", "local", "mock" or "unavailable"."""
    resp = requests.get(f"{API_BASE}/ai", timeout=20)
    _raise_for_status(resp)
    return resp.json()["ai"]

def select_files(folder: str, description: str, error_output: str, timeout: float = 450.0) -> list:
    """Ask the AI which files in a project folder are relevant to the bug. Returns their paths."""
    paths = {p.relative_to(folder).as_posix(): p for p in find_python_files(folder)}
    if not paths:
        raise ValueError("There are no Python files in that folder.")
    payload = {
        "description": description,
        "error_output": error_output,
        "files": [{"path": name, "content": outline(path)} for name, path in paths.items()],
    }
    resp = requests.post(f"{API_BASE}/files/select", json=payload, timeout=timeout)
    _raise_for_status(resp)
    chosen = resp.json()["files"]
    if not chosen:
        raise RuntimeError("The AI didn't find any relevant files. Attach them yourself with Attach files.")
    return [paths[name].as_posix() for name in chosen]

def post_bug(the_bug) -> str:
    """Send the bug report (description, error output, attached files), return its bug id."""
    print('post_bug() method invoked')
    payload = {
        "description": the_bug.get_bug_description(),
        "error_output": the_bug.get_error_output(),
        "files": _read_files(the_bug.get_files()),
    }
    resp = requests.post(f"{API_BASE}/bugs", json=payload, timeout=10)
    _raise_for_status(resp)
    return resp.json()["bug_id"]

# The timeout is above the backend's slowest case (cmsai 120s, then Ollama 300s) so slow models aren't cut off.
def get_AI_response(bug_id: str, poll_interval: float = 2.0, timeout: float = 450.0) -> dict:
    """Poll the backend until the AI answer is ready.

    Returns {"answer": plain-text diagnosis, "diagnosis": structured diagnosis with
    summary, explanation, suspected_locations, proposed_fix, confidence, parse_error}.
    """
    print('get_AI_response() method invoked')
    deadline = time.time() + timeout
    while time.time() < deadline:
        resp = requests.get(f"{API_BASE}/bugs/{bug_id}/response", timeout=10)
        resp.raise_for_status()
        data = resp.json()
        if data.get("status") == "done":
            return {"answer": data["answer"], "diagnosis": data["diagnosis"]}
        if data.get("status") == "error":
            raise RuntimeError(data.get("error", "The diagnosis could not be completed."))
        time.sleep(poll_interval)
    raise TimeoutError("AI response timed out")

def post_decision(bug_id: str, decision: str, edited_fix: list | None = None):
    """Record whether the user accepted, rejected or modified the AI's suggested fix.

    For "modify", edited_fix is the user's version: [{file, original, replacement}].
    """
    print('post_decision() method invoked')
    payload = {"decision": decision}
    if edited_fix is not None:
        payload["edited_fix"] = edited_fix
    resp = requests.post(f"{API_BASE}/bugs/{bug_id}/decision", json=payload, timeout=10)
    _raise_for_status(resp)


# sprint 4 - tim
def get_test_case(bug_id: str, timeout: float = 450.0) -> str:
    """Ask the AI for a test case. Waits for the reply, so the timeout matches get_AI_response()."""
    print('get_test_case() method invoked')
    resp = requests.get(f"{API_BASE}/test/{bug_id}", timeout=timeout)
    _raise_for_status(resp)
    return resp.json()["test_case"]

def generate_test_code(bug_id: str, suggestion: str, timeout: float = 450.0) -> str:
    """Ask the AI to turn its suggested test case into a pytest file."""
    resp = requests.post(f"{API_BASE}/test/{bug_id}/code", json={"suggestion": suggestion}, timeout=timeout)
    _raise_for_status(resp)
    return resp.json()["code"]
