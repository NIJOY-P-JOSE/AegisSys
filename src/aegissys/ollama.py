"""Loopback-only client for a locally installed Ollama model."""

import json
from http.client import HTTPConnection, HTTPException


class ModelUnavailable(Exception):
    pass


class Ollama:
    def __init__(self, model: str):
        self.model = model

    def _post(self, path: str, body: dict) -> dict:
        connection = HTTPConnection("127.0.0.1", 11434, timeout=30)
        try:
            connection.request("POST", path, json.dumps(body), {"Content-Type": "application/json"})
            response = connection.getresponse()
            if response.status != 200:
                raise ModelUnavailable(f"Ollama returned HTTP {response.status}.")
            raw = response.read(1024 * 1024 + 1)
            if len(raw) > 1024 * 1024:
                raise ModelUnavailable("Ollama response too large.")
            result = json.loads(raw)
            if not isinstance(result, dict):
                raise ModelUnavailable("Unexpected Ollama response.")
            return result
        except (ValueError, OSError, HTTPException) as exc:
            raise ModelUnavailable("Could not read the local Ollama response.") from exc
        finally:
            connection.close()

    def explain(self, observation: str, reference: str) -> str:
        info = self._post("/api/show", {"model": self.model})
        if (
            info.get("remote_model")
            or info.get("remote_host")
            or "cloud" in self.model.lower()
            or not info.get("model_info")
        ):
            raise ModelUnavailable("A locally installed model is required.")
        result = self._post(
            "/api/generate",
            {
                "model": self.model,
                "stream": False,
                "system": "Explain the observation in plain English using only the supplied note. "
                "Use one sentence. Do not infer compromise or give commands.",
                "prompt": json.dumps({"observation": observation, "reference": reference}),
                "options": {"temperature": 0, "num_predict": 120},
            },
        )
        answer = result.get("response")
        if (
            result.get("done") is not True
            or not isinstance(answer, str)
            or not 0 < len(answer.strip()) <= 1000
        ):
            raise ModelUnavailable("Ollama returned an incomplete explanation.")
        return answer.strip()
