"""Canned responses so the app can be developed and demoed without any AI service."""
import json
import time

from llm.base import LLMProvider


class MockProvider(LLMProvider):
    name = "mock"
    kind = "mock"

    def __init__(self, delay: float = 1.0):
        self.delay = delay

    def generate(self, prompt: str, json_schema: dict | None = None) -> str:
        time.sleep(self.delay)  # simulate model latency so the polling path gets exercised
        if json_schema is None:     # request for a test file
            return ("from example import sum_list\n\n\n"
                    "def test_sum_list():\n    assert sum_list([1, 2, 3]) == 6\n")
        if "files" in json_schema["properties"]:    # request to choose files
            return json.dumps({"files": json_schema["properties"]["files"]["items"]["enum"][:3]})
        if "proposed_fix" not in json_schema["properties"]:  # test case request
            return json.dumps({"summary": "Mock test case: call sum_list([1, 2, 3]) and check that it "
                                          "returns 6 without raising an IndexError."})
        return json.dumps({
            "summary": "Mock diagnosis: off-by-one error in loop bounds.",
            "explanation": "This is a canned response from the mock provider. "
                           "Set LLM_PROVIDER=cmsai or LLM_PROVIDER=ollama for real analysis.",
            "suspected_locations": [
                {"file": "example.py", "function": "sum_list", "line": 3,
                 "reason": "range(len(items) + 1) reads one element past the end."}
            ],
            "proposed_fix": [
                {"file": "example.py",
                 "original": "    for i in range(len(items) + 1):",
                 "replacement": "    for i in range(len(items)):"}
            ],
            "confidence": "high",
        })
