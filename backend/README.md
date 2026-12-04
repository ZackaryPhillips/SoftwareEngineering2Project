# Backend

Flask API that collects a bug report (description, error output, source files), sends it to an LLM, and returns a structured diagnosis.

## Run

```
cd backend
pip install -r requirements.txt
copy .env.example .env
python app.py               # serves on http://127.0.0.1:8000
```

## LLM providers (`LLM_PROVIDER`)

| Value    | What it uses | Notes |
|----------|--------------|-------|
| `mock`   | Canned response | No network or setup needed. |
| `cmsai`  | Instructor AI service at `http://cmsai:8000/generate/` | Must be on the campus network/VPN. Plain-text API, so the JSON reply is requested in the prompt and parsed best-effort. |
| `ollama` | Local model via [Ollama](https://ollama.com) | Install Ollama, then `ollama pull gemma4:e4b` (or set `OLLAMA_MODEL`). Output is constrained to the diagnosis JSON schema. |
| `auto`   | `cmsai`, then `ollama` if it can't answer | Default. Reports "AI is unavailable" if neither works. |

## API

| Method & path | Body | Returns |
|---|---|---|
| `GET /health` | | `{status, provider}` |
| `GET /ai` | | `{ai: remote\|local\|mock\|unavailable}`, the AI that would answer now |
| `POST /files/select` | `{description, error_output?, files: [{path, content}]}`, where `content` is an outline of the file | `{files: [path]}`, the files the AI finds relevant |
| `POST /bugs` | `{description, error_output?, files?: [{path, content}]}` | `202 {bug_id}` |
| `GET /bugs/<id>/response` | | `{status: pending\|done\|error, diagnosis?, answer?, error?}` |
| `POST /bugs/<id>/decision` | `{decision: accept\|reject\|modify, edited_fix?}` | `{bug_id, decision}` |
| `GET /test/<id>` | | `{bug_id, test_case}`, a suggested test in words |
| `POST /test/<id>/code` | `{suggestion}` | `{bug_id, code}`, a pytest file |

`diagnosis` has `summary`, `explanation`, `suspected_locations[]`, `proposed_fix[]` (`file`, `original`, `replacement`), `confidence`, and `parse_error` (true when the model didn't return valid JSON; the raw text is in `explanation`). `answer` is the same diagnosis as plain text, for the current GUI.
