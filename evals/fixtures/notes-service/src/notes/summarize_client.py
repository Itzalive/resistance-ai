"""Client for the hosted language-model API. Not used yet."""
from __future__ import annotations

import json
import os
import urllib.request

API_URL = "https://api.example-llm.com/v1/complete"


def complete(prompt: str, max_tokens: int = 200) -> str:
    request = urllib.request.Request(
        API_URL,
        data=json.dumps({"prompt": prompt, "max_tokens": max_tokens}).encode(),
        headers={"Authorization": f"Bearer {os.environ['LLM_API_KEY']}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read())["text"]
