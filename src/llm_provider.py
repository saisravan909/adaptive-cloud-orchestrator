from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Protocol


class LiveModelClient(Protocol):
    def classify_and_summarize(self, prompt: str) -> tuple[str, int, float]:
        """Returns (response_text, tokens_used, cost_usd)."""


@dataclass
class HttpOpenAICompatClient:
    """Minimal stdlib client for an OpenAI-compatible chat/completions endpoint."""

    base_url: str
    model: str
    api_key: str
    timeout_sec: float = 15.0

    def classify_and_summarize(self, prompt: str) -> tuple[str, int, float]:
        url = self.base_url.rstrip("/") + "/chat/completions"
        payload = {
            "model": self.model,
            "temperature": 0.0,
            "messages": [
                {"role": "system", "content": "Return concise JSON for cloud drift triage."},
                {"role": "user", "content": prompt},
            ],
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Live model request failed: {exc}") from exc

        usage = body.get("usage", {})
        tokens = int(usage.get("total_tokens", 0))
        # Conservative placeholder rate; override via LIVE_COST_PER_1K_TOKENS if needed.
        rate_per_1k = float(os.environ.get("LIVE_COST_PER_1K_TOKENS", "0.002"))
        cost_usd = round((tokens / 1000.0) * rate_per_1k, 6)
        choices = body.get("choices", [])
        text = choices[0]["message"]["content"] if choices else ""
        return text, tokens, cost_usd


def build_live_client_from_env() -> LiveModelClient:
    base_url = os.environ.get("LIVE_MODEL_BASE_URL", "").strip()
    model = os.environ.get("LIVE_MODEL_NAME", "").strip()
    api_key = os.environ.get("LIVE_MODEL_API_KEY", "").strip()
    if not base_url or not model or not api_key:
        raise RuntimeError(
            "Live mode requires LIVE_MODEL_BASE_URL, LIVE_MODEL_NAME, and LIVE_MODEL_API_KEY. "
            "Use --mode synthetic_stub for offline or CI runs."
        )
    return HttpOpenAICompatClient(base_url=base_url, model=model, api_key=api_key)
