"""Optional engine: score with a local model server, same interface and same output.

Nothing here runs by default. It needs a local OpenAI-compatible server, which keeps the
no-key, offline promise: point it at llama.cpp, Ollama, vLLM or LM Studio on localhost.

    python -m rolefit --engine model --model-url http://127.0.0.1:11434/v1 --model llama3.2

The model is asked for JSON and the reply is validated before it is trusted. When it
answers with something unusable the app shows the error instead of a made-up score.
"""

from __future__ import annotations

import json
import urllib.request
from typing import Callable

from ..engine.lexical import band_for

PROMPT = """You are screening a resume against a job description.

Return only a JSON object with these keys:
  "score": integer 0-100, how well the resume covers this job
  "matched_skills": array of strings the resume clearly shows
  "missing_skills": array of objects {{"skill": string, "must_have": boolean}}
  "notes": array of short strings explaining the score

Judge only what the resume states. Do not assume unstated experience.

JOB TITLE: {role}
JOB DESCRIPTION:
{description}

RESUME:
{resume}
"""


class EngineError(RuntimeError):
    """The engine could not produce an analysis."""


def http_post(url: str, payload: dict, headers: dict, timeout: float = 120.0) -> dict:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 - local URL
        return json.loads(response.read().decode("utf-8"))


def parse_analysis(reply: str) -> dict:
    """Pull a JSON object out of a model reply and check it has the keys we need."""
    text = reply.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise EngineError("the model did not return a JSON object")
    try:
        data = json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        raise EngineError(f"the model's JSON did not parse: {exc.msg}") from exc
    if not isinstance(data, dict):
        raise EngineError("the model returned JSON that is not an object")
    score = data.get("score")
    if not isinstance(score, (int, float)) or isinstance(score, bool):
        raise EngineError("the model's reply has no numeric score")
    matched = [str(item) for item in data.get("matched_skills") or []]
    missing = []
    for item in data.get("missing_skills") or []:
        if isinstance(item, dict):
            missing.append({"skill": str(item.get("skill", "")), "must_have": bool(item.get("must_have"))})
        else:
            missing.append({"skill": str(item), "must_have": False})
    return {
        "score": max(0, min(100, int(round(score)))),
        "matched_skills": sorted(matched),
        "missing_skills": [item for item in missing if item["skill"]],
        "notes": [str(note) for note in data.get("notes") or []],
    }


class ModelEngine:
    def __init__(
        self,
        model_url: str = "http://127.0.0.1:11434/v1",
        model: str = "llama3.2",
        post: Callable[[str, dict, dict], dict] | None = None,
        timeout: float = 120.0,
    ) -> None:
        self.name = f"model:{model}"
        self.model_url = model_url.rstrip("/")
        self.model = model
        self._post = post or (lambda url, payload, headers: http_post(url, payload, headers, timeout))

    def analyze(self, profile: dict, job: dict) -> dict:
        prompt = PROMPT.format(
            role=job.get("role") or "",
            description=job.get("description") or "",
            resume=profile.get("resume_text") or "",
        )
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
        }
        try:
            reply = self._post(f"{self.model_url}/chat/completions", payload, {"Content-Type": "application/json"})
        except Exception as exc:  # noqa: BLE001 - any transport failure is the same story to the user
            raise EngineError(f"could not reach the model server at {self.model_url}: {exc}") from exc
        try:
            content = reply["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise EngineError("the model server returned an unexpected response shape") from exc
        parsed = parse_analysis(content)
        return {
            "engine": self.name,
            "score": parsed["score"],
            "band": band_for(parsed["score"]),
            "coverage": None,
            "title_alignment": None,
            "years_fit": None,
            "required_years": None,
            "resume_years": None,
            "matched_skills": parsed["matched_skills"],
            "missing_skills": parsed["missing_skills"],
            "high_signal_gaps": [],
            "requirements": [],
            "notes": parsed["notes"],
            "weights": {},
        }
